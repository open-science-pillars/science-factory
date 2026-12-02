# Part of tools/explore.py: the person's decision on a reviewed preliminary result: the question, the answer, its standing. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("decision")`), so every name here is the tool's and the tool's are its.

# ---- the person's decision on a reviewed preliminary result -------------------------------
def decision_declared(factory=None) -> dict:
    """The factory's `procedure.decision` block: who answers and by which route (told to the agent, or practice)."""
    try:
        return common.decision_declared(sf.definition_of(Path(factory or sf.FACTORY)))
    except (Refused, KeyError, TypeError, AttributeError):
        return {}


def decision_standing(ev: list, e: dict | None) -> str | None:
    """The standing of a decision: told to the agent (`told the agent`, which says that and nothing more), or typed (practice). A
    decision an older log holds as a merged pull request stands `approved on GitHub, not checked`, and one recorded from a comment
    as such; nothing asks the platform about either, and each is taken as a steer, as one told to the agent is."""
    if not e:
        return None
    route = e["data"].get("route")
    if route == TOLD_ROUTE:
        return TOLD
    if route == sf.PULL_REQUEST:
        return sf.MERGE_FOUND
    return COMMENT_FOUND if route == COMMENT else sf.PRACTICE


def decision_now(ev: list):
    """The decision that stands for the preliminary result as it stands: given on the preliminary result on file, after its latest review. A new version,
    a correction of wording or a later review leaves the preliminary result without one, because the person answered other words."""
    on = preliminary_result_on_file(ev)
    if not on or not review_stands(ev):
        return None
    after = max([on["seq"]] + [e["seq"] for e in ev if e["kind"] == "review.verdict"])
    given = [e for e in ev if e["kind"] == "decision.recorded" and e["seq"] > after and e["data"].get("of_preliminary_result_json_sha") == on["data"]["json_sha"]]
    return given[-1] if given else None


OLD_HOLES = ("the review found holes (it was recorded before factory version 0.46.0, which sorts a review's points by consequence; read "
             "the review for them)")


def points_of(e: dict | None) -> list:
    """The points a review raised, each {n, weight, point}. A review recorded before factory version 0.46.0 carries none: its holes-found
    is read as one point that changes the conclusion, and its no-holes-found as none."""
    if not e:
        return []
    if "points" in e["data"]:
        return list(e["data"]["points"] or [])
    return [{"n": 1, "weight": common.CHANGES, "point": OLD_HOLES}] if e["data"].get("verdict") == "holes-found" else []


def standing_review(ev: list):
    """The review that covers the preliminary result as it stands, or None."""
    return last(ev, "review.verdict") if review_stands(ev) else None


def rounds_ended(ev: list):
    """The scientist's word, told to the agent, that ended the review rounds on the review that stands, or None."""
    r = standing_review(ev)
    return next((e for e in reversed(ev) if r and e["kind"] == "reviews.ended" and e["seq"] > r["seq"]
                 and e["data"].get("of_review") == r["data"]["n"]), None)


def open_changes(ev: list) -> list:
    """The points of the review that stands that change the conclusion, while the scientist has not ended the rounds: while
    there are any, the next step is to revise the preliminary result or end the exploratory study, not the decision."""
    return [] if rounds_ended(ev) else [p for p in points_of(standing_review(ev)) if p["weight"] == common.CHANGES]


def open_points(ev: list) -> list:
    """Every point of the review that stands that is still open: those that change the conclusion (left open when the scientist
    ended the rounds) and the minor points no correction has taken."""
    r = standing_review(ev)
    taken = {(e["data"]["minor-point"]["review"], e["data"]["minor-point"]["point"]) for e in ev if e["kind"] == "preliminary-result.corrected" and e["data"].get("minor-point")}
    return [p for p in points_of(r) if (r["data"]["n"], p["n"]) not in taken] if r else []


def refuse_open_changes(ev: list) -> None:
    changes = open_changes(ev)
    if changes:
        r = standing_review(ev)
        raise Refused(f"the last review (REVIEW-{r['data']['n']:03d}) raised point(s) that change the conclusion: "
                      + " ".join(common.points_in_words(changes)) + " The analyst revises the preliminary result (a new version, reviewed again) "
                      "or ends the exploratory study as a note or a stop; or the scientist ends the review rounds, told to the agent "
                      "(`told-the-agent --about end-reviews`), and the decision is then asked with these points shown plainly")


def decision_in_words(ev: list, e: dict | None) -> str:
    if not e:
        return "no person has said whether the preliminary result as it stands is worth testing"
    d = e["data"]
    words = d.get(DECISION_NEEDS.get(d["answer"], ""), "")
    st = decision_standing(ev, e)
    m = d.get("merge") or {}
    return (f"{common.decision_label(d['answer'])}" + (f" ({DECISION_NEEDS[d['answer']]}: {words})" if words else "")
            + (f", told to {e['actor']} by {d.get('told_by')}" if st == TOLD else f", by {e['actor']}")
            + (f" (a comment by {d['comment'].get('author')}, recorded before factory version 0.41.0, which took comments; nothing asks about it now)"
               if d.get("comment") else "")
            + (f" (pull request {m.get('pull_request')}, merged as {str(m.get('commit'))[:12]}, recorded before factory version 0.42.0; "
               "nothing asks the platform about it now)" if m else "")
            + (f" (in their words: \"{d['in_words']}\")" if d.get("in_words") else "")
            + f", on version {d['of_preliminary_result_version']} of the preliminary result; standing: {st}")


def decision_problems(ev: list) -> list:
    """Why the preliminary result as it stands may not go to a confirmatory study: no person said it is worth testing."""
    now = decision_now(ev)
    if now is None:
        return ["no person has said that the preliminary result as it stands is worth testing (the person tells the agent, which records it with "
                "`explore.py told-the-agent`; an agent may draft the question with `ask-decision` and never chooses the answer)"]
    if now["data"]["answer"] != "worth-testing":
        return [f"the person's decision on the preliminary result as it stands is {decision_in_words(ev, now)}, not worth-testing"]
    return []


def practice_decision(a) -> bool:
    return bool(getattr(a, "local_practice", False) or sf.Study.default_route == sf.PRACTICE or decision_declared().get("route") == sf.PRACTICE)


def figures_for_the_question(preliminary_result: dict, x: Exploration) -> list:
    """The preliminary result's figures, and the page of each notebook analysis it rests on, as links from decision/: an exported notebook page is an
    interactive figure the person opens in a browser."""
    figs = [(f["file"], f["shows"]) for f in preliminary_result.get("figures") or []]
    for e in x.events():
        if e["kind"] == "analysis.run" and e["data"]["id"] in (preliminary_result.get("evidence") or []):
            figs += [(f["file"], f"the notebook page of {e['data']['id']}: {' '.join(str(e['data'].get('why') or '').split())[:200]}")
                     for f in e["data"].get("figures") or [] if str(f["file"]).endswith(PAGE) and f["file"] not in [g for g, _ in figs]]
    if not figs:
        return []
    out = ["**Figures to look at.**", ""]
    for file, shows in figs:
        out.append(f"- [{shows}](../{file})" + (" (an interactive notebook page: open it in a browser; it loads marimo's page code from a "
                                                   f"public site, and the outputs are inside the file. It is {SECOND_RUN})" if file.endswith(PAGE) else ""))
    return out + [""]


def open_points_for_the_question(ev: list, verdict: dict) -> list:
    """The last review's open points, shown plainly to the person asked the decision: those that change the conclusion, left open
    because the scientist ended the review rounds, and the minor points no correction has taken."""
    pts = open_points(ev)
    ended = rounds_ended(ev)
    if not pts:
        return [f"**What the last review left open.** Nothing: REVIEW-{verdict['data']['n']:03d} raised no point that is still open.", ""]
    out = [f"**What the last review left open (REVIEW-{verdict['data']['n']:03d}).**"
           + (f" You ended the review rounds (\"{ended['data']['in_words']}\"), so the points that change the conclusion were not answered." if ended else ""), ""]
    return out + [f"- {line}" for line in common.points_in_words(pts)] + [""]


def repo_path(x: Exploration) -> str:
    """The exploratory study's path from the top of the repository that holds it, for text a person or a comment reads: never a
    path of the machine the command ran on (G4). Outside a repository, `explorations/<name>` where it sits in such a folder."""
    repo = sf.repo_of(x)
    d = x.d.resolve()
    if repo is not None and d.is_relative_to(repo):
        return d.relative_to(repo).as_posix()
    return f"explorations/{x.d.name}" if x.d.parent.name == "explorations" else x.d.name


def render_question(preliminary_result: dict, q: dict, x: Exploration, verdict: dict) -> str:
    sha = sf.sha_file(x.d / "preliminary-result.json")
    rel = repo_path(x)
    route = decision_declared().get("route")
    practice = (f"`uv run tools/explore.py decision --exploration {rel} --by human:<you> --answer worth-testing --read-preliminary-result {sha} "
                "--local-practice`.")
    if route == TOLD_ROUTE:
        how = ["**Tell the agent your answer, in your own words.** It records your answer and your words as you said them, with your "
               "name, standing `told the agent`. You type nothing, and nothing else is asked of you.", "",
               "## For the agent", "",
               "Take the person's answer and their words as they said them, and record them; never choose the answer for them:", "",
               "```", f"uv run tools/explore.py told-the-agent --exploration {rel} --by agent:<you> --model <model> --told-by \"<their name>\" "
               f"--answer <answer> --in-words \"<what the person said>\" --read-preliminary-result {sha}", "```", "",
               "with `--direction`, `--reason` or `--expertise` in their words for the other three answers."]
    else:
        how = ["On this factory the answer is typed (practice):", "", practice]
    return "\n".join([
        f"# Is it worth testing? Version {preliminary_result['version']} of the preliminary result from {preliminary_result['exploration']}", "",
        "An agent drafted this question; the answer is a person's. " + ("They tell the agent, which records it in their words and "
                                                                       "never chooses it. " if route == TOLD_ROUTE else
                                                                       "They type it themselves; no agent records it. ") + "The preliminary result was reviewed "
        f"(verdict: {str(verdict['data']['verdict']).replace('-', ' ')}). Read it (`preliminary-result.md`) and look at its figures yourself before you answer.", "",
        *figures_for_the_question(preliminary_result, x),
        *open_points_for_the_question(x.events(), verdict),
        *([estimate_line(preliminary_result), ""] if preliminary_result.get("estimate") else []),
        f"**What the preliminary result shows.** {' '.join(str(q['what_the_preliminary_result_shows']).split())}", "",
        f"**Why it might matter.** {' '.join(str(q['why_it_might_matter']).split())}", "",
        f"**What would make it unremarkable.** {' '.join(str(q['what_would_make_it_unremarkable']).split())}", ""]
        + ((["**The options it sets out, none chosen.**", ""] + [f"{chr(97 + i)}. {' '.join(str(o).split())}" for i, o in enumerate(q["options"])] + [""])
           if q.get("options") else []) + [
        "## How to answer", "",
        "One of four: worth testing (it goes to a confirmatory study, on held-out data); try something else first, with the direction in "
        "words (the exploratory study goes on, with that as its next question); not worth testing, with a reason (the exploratory study ends, noted, "
        "which is not a failure); needs an expert, with the kind of expertise wanted.", "", *how, "",
        f"For trying the tools out, typed (practice): {practice}" if route != sf.PRACTICE else "", ""])


def cmd_ask_decision(x: Exploration, a) -> None:
    """An agent drafts the question a person is asked about a reviewed preliminary result: what it shows, why it might matter, what would
    make it unremarkable. The answer is not this command's: `decision` is a person's."""
    ev = x.events()
    x.started()
    on = preliminary_result_on_file(ev)
    if not on:
        raise Refused("no preliminary result is recorded; a decision is asked about a preliminary result")
    if not review_stands(ev):
        raise Refused("the preliminary result as it stands has not been reviewed: a person is asked about a preliminary result after a reviewer has picked holes in it")
    refuse_open_changes(ev)
    if str(getattr(a, "read_preliminary_result", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-preliminary-result` gives the sha256 of the preliminary-result.json the question is about, and the preliminary result on file is {on['data']['json_sha']}")
    try:
        q = yaml.safe_load(Path(a.file).read_text())
    except (OSError, yaml.YAMLError) as err:
        raise Refused(f"the question file cannot be read as YAML ({err})")
    if not isinstance(q, dict) or not set(QUESTION_KEYS) <= set(q) or set(q) - set(QUESTION_KEYS) - set(QUESTION_OPTIONAL):
        raise Refused("the question file has these keys: " + ", ".join(QUESTION_KEYS) + ", and may have `options`: the ways on "
                      "the preliminary result sets out for the person, none chosen")
    short = [k for k in QUESTION_KEYS if not isinstance(q[k], str) or len(q[k].split()) < 5]
    if short:
        raise Refused("each part of the question is a sentence or more, in words: " + ", ".join(short))
    if "options" in q and (not isinstance(q["options"], list) or len(q["options"]) < 2
                           or any(not isinstance(o, str) or len(o.split()) < 3 for o in q["options"])):
        raise Refused("`options` is a list of two or more ways on, each in words; leave the key out when the preliminary result sets out none")
    preliminary_result = json.loads((x.d / "preliminary-result.json").read_text())
    n = count(ev, "decision.asked") + 1
    out = x.d / "decision"
    out.mkdir(exist_ok=True)
    dest = out / f"QUESTION-{n:03d}.md"
    dest.write_text(render_question(preliminary_result, q, x, last(ev, "review.verdict")))
    x.add(a.by, "decision.asked", {"n": n, "file": f"decision/{dest.name}", "sha": sf.sha_file(dest), "of_preliminary_result_version": on["data"]["version"],
                                  "of_preliminary_result_json_sha": on["data"]["json_sha"]})
    told = decision_declared().get("route") == TOLD_ROUTE
    print(f"decision question {n} written ({WAY}): decision/{dest.name}. It is for a person; the answer is theirs. "
          + ("They tell you, and you record it in their words (`explore.py told-the-agent`), never choosing it" if told else
             "They type it themselves (`explore.py decision`), and no agent records it"))


def cmd_decision(x: Exploration, a) -> None:
    """A person's answer to a reviewed preliminary result, typed for practice. The person's word told to the agent is `told-the-agent`."""
    ev = x.events()
    x.started()
    if breached(ev):
        raise Refused("this exploratory study is spoiled (held-out data reached it); there is no preliminary result to answer")
    if last(ev, "exploration.ended"):
        raise Refused("this exploratory study has ended; a decision is given on a reviewed preliminary result before the end")
    on = preliminary_result_on_file(ev)
    if not on:
        raise Refused("no preliminary result is recorded; a decision answers a preliminary result")
    if not review_stands(ev):
        raise Refused("the preliminary result as it stands has not been reviewed: a person answers a preliminary result after a reviewer has picked holes in it")
    refuse_open_changes(ev)
    declared = decision_declared(getattr(a, "factory", None))
    if not str(a.by).startswith("human:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
        raise Refused("the decision is a person's answer, typed under human:<their id> for practice. An agent records it only as the "
                      "person told it (`told-the-agent`), never as its own")
    if not practice_decision(a):
        raise Refused("on this factory a decision is the person's word to the agent, which the agent records in their words "
                      "(`told-the-agent`). Typed at a command line it is practice, and says so: add `--local-practice` to try the tools out")
    if str(getattr(a, "read_preliminary_result", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-preliminary-result` gives the sha256 of the preliminary-result.json you read (`status` prints it); the preliminary result on file is {on['data']['json_sha']}")
    answer, said = answer_and_words(a)
    words, route, extra = next(iter(said.values()), ""), sf.PRACTICE, {}
    record_decision(x, a.by, ev, on, answer, words, route, extra)


def record_decision(x: Exploration, by: str, ev: list, on: dict, answer: str, words, route: str, extra: dict) -> dict:
    """The decision written into the log, however it came: its answer, its words, the preliminary result and the question it answers, then what
    follows from it (a preliminary result not worth testing ends the exploratory study as a preliminary result noted)."""
    if answer not in DECISION_ANSWERS:
        raise Refused(f"the answer is one of {', '.join(DECISION_ANSWERS)}")
    words = " ".join(str(words or "").split())
    if answer in DECISION_NEEDS and len(words.split()) < 3:
        raise Refused(f"{answer} says its {DECISION_NEEDS[answer]} in words (`--{DECISION_NEEDS[answer]}`)")
    asked = [e for e in ev if e["kind"] == "decision.asked" and e["data"]["of_preliminary_result_json_sha"] == on["data"]["json_sha"]]
    data = {"answer": answer, "of_preliminary_result_version": on["data"]["version"], "of_preliminary_result_json_sha": on["data"]["json_sha"], "route": route,
            "question": {k: asked[-1]["data"][k] for k in ("n", "file", "sha")} if asked else None}
    if answer in DECISION_NEEDS:
        data[DECISION_NEEDS[answer]] = words
    data.update(extra)
    e = x.add(by, "decision.recorded", data)
    if answer == "not-worth-testing":
        x.add(by, "exploration.ended", {"outcome": "preliminary-result-noted", "summary": words, "decision": {"seq": e["seq"], "hash": e["hash"]}})
    then = {"worth-testing": "the analyst may end the exploratory study as a preliminary result, and the coordinating agent may hand it over",
            "try-something-else": f"the exploratory study goes on, with this as its next question: {words}. A new preliminary result is reviewed and answered again",
            "not-worth-testing": "the exploratory study has ended as a preliminary result noted: not a failure, and nothing is handed over",
            "needs-an-expert": f"the preliminary result waits for someone with this expertise: {words}. Their decision, on the same preliminary result, decides"}[answer]
    print(f"answer to \"is it worth testing?\" recorded ({WAY}): {common.decision_label(answer)} (the decision `{answer}`)"
          + (" (practice: typed at a command line)" if route == sf.PRACTICE else
                                                   f" (told the agent by {extra.get('told_by')}; standing `{TOLD}`)") + f". Next: {then}")
    return e


def answer_and_words(a) -> tuple:
    """(the answer, its words as a mapping) from a command's options: one of the four answers, and the direction, reason or expertise
    that goes with it, in the person's words."""
    if a.answer not in DECISION_ANSWERS:
        raise Refused(f"the answer is one of {', '.join(DECISION_ANSWERS)}")
    need = DECISION_NEEDS.get(a.answer)
    for k in set(DECISION_NEEDS.values()) - {need}:
        if getattr(a, k, None):
            raise Refused(f"`--{k}` goes with {next(w for w, n in DECISION_NEEDS.items() if n == k)}, not with {a.answer}")
    words = {}
    if need:
        said = " ".join(str(getattr(a, need, None) or "").split())
        if len(said.split()) < 3:
            raise Refused(f"{a.answer} says its {need} in words (`--{need}`)")
        words[need] = said
    return a.answer, words


def person_words(a) -> str:
    in_words = str(getattr(a, "in_words", None) or "").strip()
    if len(in_words.split()) < 3:
        raise Refused("`--in-words` is what the person said, in their own words, as they said it, so that whoever reads the record sees "
                      "that the answer is theirs")
    return in_words


def cmd_told_the_agent(x: Exploration, a) -> None:
    """The person's decision told to the agent in plain words, recorded by that agent in their words, with the name it was given:
    standing `told the agent`, which says exactly that and claims nothing about who spoke. It starts a confirmatory study's plan; the
    study's registration is still the person's own act."""
    ev = x.events()
    x.started()
    about = getattr(a, "about", None) or "decision"
    if about not in TOLD_ABOUT:
        raise Refused(f"`--about` is one of {', '.join(TOLD_ABOUT)}")
    if about != "decision":
        return TOLD_ABOUT[about](x, a, ev)
    if not getattr(a, "answer", None):
        raise Refused("the decision told to the agent gives the person's answer (`--answer`): " + ", ".join(DECISION_ANSWERS))
    declared = decision_declared(getattr(a, "factory", None))
    if declared.get("route") != TOLD_ROUTE:
        raise Refused(f"this factory takes the decision as {declared.get('route') or 'nothing it names'}, not as the person's word to the agent: "
                      "typed, with `decision --local-practice`")
    if not str(a.by).startswith("agent:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
        raise Refused("a decision told to the agent is recorded by that agent, under agent:<its name>; a person types none (typed, it is "
                      "`decision --local-practice`)")
    on, _verdict = decision_wanting(x, ev)
    if str(getattr(a, "read_preliminary_result", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-preliminary-result` gives the sha256 of the preliminary-result.json the person answered (`status` prints it); the preliminary result on file is {on['data']['json_sha']}")
    told_by = " ".join(str(getattr(a, "told_by", None) or "").split())
    if not told_by or re.match(r"(?i)(human|agent|platform):", told_by):
        raise Refused("`--told-by` is the person's name or login in words, as they gave it (such as Dana Lee or dlee): it is shown as given "
                      "and checked by nothing, so it is no actor's id")
    answer, words = answer_and_words(a)
    record_decision(x, a.by, ev, on, answer, next(iter(words.values()), ""), TOLD_ROUTE,
                   {"told_by": told_by, "in_words": person_words(a), "told_at": sf.now()})


def decision_wanting(x: Exploration, ev: list) -> tuple:
    """(the preliminary result on file, its review) when a person's decision may be written up for it now, or a refusal: the checks `decision`
    makes, and that no decision stands on the preliminary result as it stands (but one that asks for an expert, whose answer is still wanted)."""
    if breached(ev):
        raise Refused("this exploratory study is spoiled (held-out data reached it); there is no preliminary result to answer")
    if last(ev, "exploration.ended"):
        raise Refused("this exploratory study has ended; a decision is given on a reviewed preliminary result before the end")
    on = preliminary_result_on_file(ev)
    if not on:
        raise Refused("no preliminary result is recorded; a decision answers a preliminary result")
    if not review_stands(ev):
        raise Refused("the preliminary result as it stands has not been reviewed: a person answers a preliminary result after a reviewer has picked holes in it")
    refuse_open_changes(ev)
    now = decision_now(ev)
    if now is not None and now["data"]["answer"] != "needs-an-expert":
        raise Refused(f"a decision already stands on the preliminary result as it stands ({now['data']['answer']}, by {now['actor']}): a new one is "
                      "asked on a new version of the preliminary result, after its review")
    return on, last(ev, "review.verdict")


# ---- what the scientist tells the agent besides the decision: the end of the review rounds, a judgement call ----------
def told_by_and_words(a) -> tuple:
    """(the person's name as they gave it, their words) for anything told to the agent, or a refusal."""
    if not str(a.by).startswith("agent:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
        raise Refused("what a person tells the agent is recorded by that agent, under agent:<its name>; a person types none")
    told_by = " ".join(str(getattr(a, "told_by", None) or "").split())
    if not told_by or re.match(r"(?i)(human|agent|platform):", told_by):
        raise Refused("`--told-by` is the person's name or login in words, as they gave it (such as Dana Lee or dlee): it is shown as given "
                      "and checked by nothing, so it is no actor's id")
    return told_by, person_words(a)


def told_end_reviews(x: Exploration, a, ev: list) -> None:
    """The scientist ends the review rounds on the preliminary result as it stands, told to the agent in their words: the preliminary result goes to the so
    what with the last review's open points shown plainly."""
    told_by, words = told_by_and_words(a)
    if breached(ev) or last(ev, "exploration.ended"):
        raise Refused("this exploratory study has ended or is spoiled; there are no review rounds to end")
    on = preliminary_result_on_file(ev)
    if not on or not review_stands(ev):
        raise Refused("the preliminary result as it stands has not been reviewed: the rounds are ended after a review, on the points it raised")
    if str(getattr(a, "read_preliminary_result", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-preliminary-result` gives the sha256 of the preliminary-result.json the person read; the preliminary result on file is {on['data']['json_sha']}")
    changes = open_changes(ev)
    if not changes:
        raise Refused("the review that stands raised nothing open that changes the conclusion, so there are no rounds to end: the so "
                      "what can be asked now")
    r = standing_review(ev)
    x.add(a.by, "reviews.ended", {"of_review": r["data"]["n"], "of_preliminary_result_version": on["data"]["version"], "of_preliminary_result_json_sha": on["data"]["json_sha"],
                                  "told_by": told_by, "in_words": words, "route": TOLD_ROUTE, "told_at": sf.now(), "open_points": changes})
    print(f"review rounds ended ({WAY}), told the agent by {told_by}; standing `{TOLD}`. The preliminary result goes to the decision with these points "
          "of REVIEW-" + f"{r['data']['n']:03d} left open, shown plainly: " + " ".join(common.points_in_words(changes)))


TOLD_ABOUT = {"decision": None, "end-reviews": told_end_reviews}


# ---- judgement calls: a method choice that decides the answer, put to the scientist early ----------
CALL_KEYS = ("choices", "question", "why_it_decides", "options")


def judgement_calls(ev: list) -> list:
    """Every judgement call put to the scientist, each {asked, answered (or None)}, in the order asked."""
    answers = {e["data"]["call"]: e for e in ev if e["kind"] == "judgement.answered"}
    return [{"asked": e, "answered": answers.get(e["data"]["id"])} for e in ev if e["kind"] == "judgement.asked"]


def choices_judged(ev: list) -> set:
    """The recorded choices a judgement call put to the scientist and they answered."""
    return {c for j in judgement_calls(ev) if j["answered"] for c in j["asked"]["data"]["choices"]}


def told_in_words(ev: list) -> list:
    """What the scientist told the agent besides the decision, as (question, answer) in plain words: each judgement call with its
    answer, and the end of the review rounds. For the preliminary result, the hand-over and the registration request, under "What you told the agent"."""
    out = []
    for e in early_answers(ev):  # factory version 0.49.1: the scientist's early answers, first, as they were given
        d = e["data"]
        out.append((f"{d['question']} ({d['id']}, an early answer)", f"\"{d['in_words']}\", told the agent by {d['told_by']}"))
    for j in judgement_calls(ev):
        d = j["asked"]["data"]
        if j["answered"]:
            ad = j["answered"]["data"]
            out.append((f"{d['question']} ({d['id']}, on {', '.join(d['choices'])})",
                        f"\"{ad['in_words']}\"" + (f" (chose: {ad['chose']})" if ad.get("chose") else "") + f", told the agent by {ad['told_by']}"))
        else:
            out.append((f"{d['question']} ({d['id']}, on {', '.join(d['choices'])})", "not answered yet"))
    for e in ev:
        if e["kind"] == "reviews.ended":
            out.append((f"Enough review rounds, after REVIEW-{e['data']['of_review']:03d} on preliminary result version {e['data']['of_preliminary_result_version']}?",
                        f"\"{e['data']['in_words']}\", told the agent by {e['data']['told_by']}; points left open: "
                        + " ".join(common.points_in_words(e["data"]["open_points"]))))
    return out


def cmd_ask_the_scientist(x: Exploration, a) -> None:
    """The coordinating agent puts a judgement call to the scientist in plain words: a method choice that decides the answer, its
    options and the effect of each on the answer. The first call carries what the fit note said the work needs from a person."""
    ev = x.events()
    x.started()
    x.check_actor(a.by)
    if a.by.casefold() in did_the_work(ev):
        raise Refused(f"{a.by} did part of this exploratory study; the coordinating agent, which did none of it, puts the call to the scientist")
    if breached(ev) or last(ev, "exploration.ended"):
        raise Refused("this exploratory study has ended or is spoiled; a judgement call is put while the work can still follow it")
    try:
        call = yaml.safe_load(Path(a.file).read_text())
    except (OSError, yaml.YAMLError) as err:
        raise Refused(f"the judgement call cannot be read as YAML ({err})")
    if not isinstance(call, dict) or set(call) != set(CALL_KEYS):
        raise Refused("a judgement call has exactly these keys: choices (the recorded choices it is about, such as [CHOICE-002]), question "
                      "(in plain words, ending in a question mark), why_it_decides (why this choice decides the answer), options (two or "
                      "more, each {option: words, effect_on_the_answer: words})")
    recorded = {e["data"]["id"] for e in ev if e["kind"] == "choice.recorded"}
    named = call["choices"] if isinstance(call["choices"], list) else []
    if not named or [c for c in named if c not in recorded]:
        raise Refused("`choices` lists recorded choices (CHOICE-001, ...): " + (", ".join(c for c in map(str, named) if c not in recorded)
                                                                                + " not in the log" if named else "none given"))
    q = " ".join(str(call["question"] or "").split())
    if len(q.split()) < 5 or not q.endswith("?"):
        raise Refused("`question` is put in plain words, five or more, and ends in a question mark")
    why = " ".join(str(call["why_it_decides"] or "").split())
    if len(why.split()) < 5:
        raise Refused("`why_it_decides` says in words why this choice decides the answer")
    opts = call["options"]
    if (not isinstance(opts, list) or len(opts) < 2 or any(not isinstance(o, dict) or set(o) != {"option", "effect_on_the_answer"}
                                                           or len(str(o["option"]).split()) < 2 or len(str(o["effect_on_the_answer"]).split()) < 3
                                                           for o in opts)):
        raise Refused("`options` is two or more ways to make the choice, each {option: words, effect_on_the_answer: how the answer moves "
                      "with it, in words}")
    n = count(ev, "judgement.asked") + 1
    cid = f"CALL-{n:03d}"
    fit = last(ev, "fit.noted")
    taste = (fit["data"].get("taste_needed") if fit else None) if n == 1 else None
    out = x.d / "judgement"
    out.mkdir(exist_ok=True)
    dest = out / f"{cid}.md"
    dest.write_text("\n".join([
        f"# A judgement call for you, from {x.d.name} (exploring): {q}", "",
        "An agent drafted this question; the answer is yours. Tell the agent in your own words; it records them as you said them and "
        "never chooses for you. The work follows your answer, and the preliminary result and the plan show it under \"What you told the agent\".", "",
        *([f"**What the fit note at intake said this work needs from a person.** {taste}", ""] if taste else
          ["**The fit note at intake.** None was written, so nothing says what this work needs from a person.", ""] if n == 1 else []),
        f"**Why this choice decides the answer.** {why}", "",
        f"**The choices it is about.** {', '.join(named)}", "",
        "**The options, and what each does to the answer.**", ""]
        + [f"{chr(97 + i)}. {' '.join(str(o['option']).split())}: {' '.join(str(o['effect_on_the_answer']).split())}" for i, o in enumerate(opts)]
        + ["", "## For the agent", "", "Record the person's answer as they said it, with the name they give you:", "", "```",
           f"uv run tools/explore.py told-the-agent --exploration {repo_path(x)} --by agent:<you> --model <model> --about judgement-call "
           f"--call {cid} --told-by \"<their name>\" --in-words \"<what the person said>\" [--chose \"<the option, in their words>\"]", "```", ""]))
    x.add(a.by, "judgement.asked", {"id": cid, "file": f"judgement/{dest.name}", "sha": sf.sha_file(dest), "choices": named, "question": q,
                                    "why_it_decides": why, "options": [{k: " ".join(str(o[k]).split()) for k in o} for o in opts],
                                    "fit_taste_needed": taste})
    print(f"judgement call {cid} written ({WAY}): judgement/{dest.name}. Put it to the scientist in plain words and record their answer in "
          "their words (`explore.py told-the-agent --about judgement-call`); never choose it")


def told_judgement_call(x: Exploration, a, ev: list) -> None:
    told_by, words = told_by_and_words(a)
    cid = str(getattr(a, "call", None) or "").strip().upper()
    j = next((j for j in judgement_calls(ev) if j["asked"]["data"]["id"] == cid), None)
    if not j:
        raise Refused("`--call` names a judgement call put with `ask-the-scientist` (such as CALL-001)" + (f"; there is no {cid}" if cid else ""))
    if j["answered"]:
        raise Refused(f"{cid} is answered already ({j['answered']['data']['in_words']!r}); a new question is a new call")
    chose = " ".join(str(getattr(a, "chose", None) or "").split()) or None
    x.add(a.by, "judgement.answered", {"call": cid, "told_by": told_by, "in_words": words, "chose": chose, "route": TOLD_ROUTE, "told_at": sf.now()})
    print(f"judgement call {cid} answered ({WAY}), told the agent by {told_by}; standing `{TOLD}`. The work follows it, and the preliminary result shows it")


TOLD_ABOUT["judgement-call"] = told_judgement_call


def early_answers(ev: list) -> list:
    """The scientist's early answers (factory version 0.49.1), told the agent: each question asked before a choice was written down."""
    return [e for e in ev if e["kind"] == "early.answered"]


def told_early_answer(x: Exploration, a, ev: list) -> None:
    """The scientist's answer to a question the agent asked early, before any choice is written down (such as what difference would
    matter), told to the agent and recorded in their words, with the question as it was put: standing `told the agent`. It decides
    nothing by itself; the preliminary result, the trail, the hand-over and the request to register show it under what you told the agent."""
    told_by, words = told_by_and_words(a)
    if breached(ev) or last(ev, "exploration.ended"):
        raise Refused("this exploratory study has ended or is spoiled; an early answer is recorded while the work can still follow it")
    q = " ".join(str(getattr(a, "question", None) or "").split())
    if len(q.split()) < 5 or "?" not in q:
        raise Refused("an early answer gives the question the agent asked (`--question`), in plain words, five or more, with its question mark")
    n = len(early_answers(ev)) + 1
    x.add(a.by, "early.answered", {"id": f"EARLY-{n:03d}", "question": q, "told_by": told_by, "in_words": words, "route": TOLD_ROUTE,
                                   "told_at": sf.now(), "after_analyses": count(ev, "analysis.run")})
    print(f"early answer EARLY-{n:03d} recorded ({WAY}), told the agent by {told_by}; standing `{TOLD}`. The preliminary result and the trail show it")


TOLD_ABOUT["early-answer"] = told_early_answer
