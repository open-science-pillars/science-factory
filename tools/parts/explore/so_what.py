# Part of tools/explore.py: the person's so what on a reviewed lead: the question, the answer, its standing. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("so_what")`), so every name here is the tool's and the tool's are its.

# ---- the person's so what on a reviewed lead -------------------------------
def so_what_declared(factory=None) -> dict:
    """The definition's `procedure.so_what` block: who answers and by which route (told to the agent, a pull request, or
    practice), and, as a pull request, through which harness, for which repository, onto which branch and with how many
    approvals (the definition's `procedure.platform`)."""
    try:
        return common.so_what_declared(sf.definition_of(Path(factory or sf.FACTORY)))
    except (Refused, KeyError, TypeError, AttributeError):
        return {}


def so_what_standing(ev: list, e: dict | None, live: dict | None = None) -> str | None:
    """The standing of a so what: told to the agent (`told the agent`, which says that and nothing more); a merged pull request
    the job recorded (`merge found, people not verified`), or `verified`, and that only on the platform's answer asked now
    (`so_what_ask_now`); or typed (practice). A verification in the log is a note of what was asked and when, and decides nothing."""
    if not e:
        return None
    route = e["data"].get("route")
    if route == TOLD_ROUTE:
        return TOLD
    if route == SO_WHAT_PR:
        return sf.VERIFIED if sf.counts(live) else sf.MERGE_FOUND
    return COMMENT_FOUND if route == COMMENT else sf.PRACTICE


def so_what_ask_now(x: "Exploration", e: dict | None, factory=None) -> dict | None:
    """The platform, asked now about the merged pull request a so what was recorded from, as the lock is (`sf.verify_act`, with
    the folder so-what-request/): the answer, or None for a so what told to the agent or typed."""
    if not e or e["data"].get("route") != SO_WHAT_PR:
        return None
    key = (str(x.d), e["hash"], "so-what")
    if sf.LIVE is not None and key in sf.LIVE:
        return sf.LIVE[key]
    try:
        got = sf.verify_act(x, x.events(), e, sf.SO_WHAT_ACT, Path(factory or sf.FACTORY))
    except (Refused, KeyError, TypeError, ValueError) as r:
        got = {"act": sf.SO_WHAT_ACT, "of": {"seq": e["seq"], "hash": e["hash"]}, "result": sf.NOT_CHECKED, "problems": [str(r)], "told": {},
               "asked": [], "stand_in_for_the_platform": sf.PLATFORM_CALL is not None}
    got = {**got, "asked_now_at": sf.now()}
    if sf.LIVE is not None:
        sf.LIVE[key] = got
    return got


def so_what_now(ev: list):
    """The so what that stands for the lead as it stands: given on the lead on file, after its latest review. A new version,
    a correction of wording or a later review leaves the lead without one, because the person answered other words."""
    on = lead_on_file(ev)
    if not on or not review_stands(ev):
        return None
    after = max([on["seq"]] + [e["seq"] for e in ev if e["kind"] == "review.verdict"])
    given = [e for e in ev if e["kind"] == "so-what.recorded" and e["seq"] > after and e["data"].get("of_lead_json_sha") == on["data"]["json_sha"]]
    return given[-1] if given else None


def so_what_last_checked(ev: list, e: dict | None) -> str | None:
    """What the log says the platform answered about a so what when last asked: shown, never decisive."""
    if not e:
        return None
    checks = [v for v in ev if v["kind"] == "so-what.verification" and (v["data"].get("of") or {}).get("hash", e["hash"]) == e["hash"]
              and (v["data"].get("of") or {}).get("seq") == e["seq"] and v["data"].get("result") in (sf.VERIFIED, sf.REFUTED)]
    if not checks or checks[-1]["data"].get("result") != sf.VERIFIED:
        return None
    return f"verified when last checked at {checks[-1]['at']}; not re-checked now (as the log records it: a note, which decides nothing)"


def so_what_in_words(ev: list, e: dict | None, live: dict | None = None) -> str:
    if not e:
        return "no person has said whether the lead as it stands is worth confirming"
    d = e["data"]
    words = d.get(SO_WHAT_NEEDS.get(d["answer"], ""), "")
    st = so_what_standing(ev, e, live)
    note = so_what_last_checked(ev, e) if st != sf.VERIFIED else None
    m = d.get("merge") or {}
    return (f"{d['answer']}" + (f" ({SO_WHAT_NEEDS[d['answer']]}: {words})" if words else "")
            + (f", told to {e['actor']} by {d.get('told_by')}" if st == TOLD else f", by {e['actor']}")
            + (f" (a comment by {d['comment'].get('author')}, recorded before definition 0.41.0, which took comments; nothing asks about it now)"
               if d.get("comment") else "")
            + (f" (pull request {m.get('pull_request')}, merged as {str(m.get('commit'))[:12]}; approved, as the job recorded it, by "
               + ", ".join((m.get("people") or {}).get("approved") or ["nobody named"])
               + (", confirmed by the platform asked now" if st == sf.VERIFIED else ", not confirmed by the platform") + ")" if m else "")
            + (f" (in their words: \"{d['in_words']}\")" if d.get("in_words") else "")
            + f", on lead version {d['of_lead_version']}; standing: {st}" + (", asked now" if m else "")
            + (f" ({note})" if note else ""))


def so_what_problems(ev: list) -> list:
    """Why the lead as it stands may not go to a confirming study: no person said it is worth confirming."""
    now = so_what_now(ev)
    if now is None:
        return ["no person has said that the lead as it stands is worth confirming (the person tells the agent, which records it with "
                "`explore.py told-the-agent`, or approves a so-what request where the definition takes it as a pull request; an agent may "
                "draft the question with `ask-so-what` and never chooses the answer)"]
    if now["data"]["answer"] != "worth-confirming":
        return [f"the person's so what on the lead as it stands is {so_what_in_words(ev, now)}, not worth-confirming"]
    return []


def practice_so_what(a) -> bool:
    return bool(getattr(a, "local_practice", False) or sf.Study.default_route == sf.PRACTICE or so_what_declared().get("route") == sf.PRACTICE)


def figures_for_the_question(lead: dict, x: Exploration) -> list:
    """The lead's figures, and the page of each notebook look it rests on, as links from so-what/: an exported notebook page is an
    interactive figure the person opens in a browser."""
    figs = [(f["file"], f["shows"]) for f in lead.get("figures") or []]
    for e in x.events():
        if e["kind"] == "look.run" and e["data"]["id"] in (lead.get("evidence") or []):
            figs += [(f["file"], f"the notebook page of {e['data']['id']}: {' '.join(str(e['data'].get('why') or '').split())[:200]}")
                     for f in e["data"].get("figures") or [] if str(f["file"]).endswith(PAGE) and f["file"] not in [g for g, _ in figs]]
    if not figs:
        return []
    out = ["**Figures to look at.**", ""]
    for file, shows in figs:
        out.append(f"- [{shows}](../{file})" + (" (an interactive notebook page: open it in a browser; it loads marimo's page code from a "
                                                   f"public site, and the outputs are inside the file. It is {SECOND_RUN})" if file.endswith(PAGE) else ""))
    return out + [""]


def repo_path(x: Exploration) -> str:
    """The exploration's path from the top of the repository that holds it, for text a person or a comment reads: never a
    path of the machine the command ran on (G4). Outside a repository, `explorations/<name>` where it sits in such a folder."""
    repo = sf.repo_of(x)
    d = x.d.resolve()
    if repo is not None and d.is_relative_to(repo):
        return d.relative_to(repo).as_posix()
    return f"explorations/{x.d.name}" if x.d.parent.name == "explorations" else x.d.name


def render_question(lead: dict, q: dict, x: Exploration, verdict: dict) -> str:
    sha = sf.sha_file(x.d / "lead.json")
    rel = repo_path(x)
    route = so_what_declared().get("route")
    practice = (f"`uv run tools/explore.py so-what --exploration {rel} --by human:<you> --answer worth-confirming --read-lead {sha} "
                "--local-practice`.")
    if route == TOLD_ROUTE:
        how = ["**Tell the agent your answer, in your own words.** It records your answer and your words as you said them, with your "
               "name, standing `told the agent`. You type nothing, and nothing else is asked of you.", "",
               "## For the agent", "",
               "Take the person's answer and their words as they said them, and record them; never choose the answer for them:", "",
               "```", f"uv run tools/explore.py told-the-agent --exploration {rel} --by agent:<you> --model <model> --told-by \"<their name>\" "
               f"--answer <answer> --in-words \"<what the person said>\" --read-lead {sha}", "```", "",
               "with `--direction`, `--reason` or `--expertise` in their words for the other three answers."]
    elif route == SO_WHAT_PR:
        how = ["**Tell the agent your answer, in your own words.** The agent writes it up as a pull request: your answer and your words "
               "first, then the lead, its figures and the review. You read it and approve it, and the approval is your so what. "
               "You type no path and no checksum.", "",
               "## For the agent", "",
               "Take the person's answer and their words as they said them, and write the request (it records nothing as decided):", "",
               "```", f"uv run tools/explore.py request-so-what --exploration {rel} --by agent:<you> --model <model> --answer <answer> "
               f"--in-words \"<what the person said>\" --read-lead {sha}", "```", "",
               "with `--direction`, `--reason` or `--expertise` in their words for the other three answers. Then push it by the commands "
               "the tool prints; the pull request is the person's to approve. Never record the answer yourself."]
    else:
        how = ["On this factory the so what is typed (practice):", "", practice]
    return "\n".join([
        f"# The so what: is lead version {lead['version']} of {lead['exploration']} worth confirming?", "",
        "An agent drafted this question; the answer is a person's, and no agent records it. The lead was reviewed "
        f"(verdict `{verdict['data']['verdict']}`, `{verdict['data']['file']}`). Read the lead (`lead.md`) and look at its figures yourself before you answer.", "",
        *figures_for_the_question(lead, x),
        f"**What the lead shows.** {' '.join(str(q['what_the_lead_shows']).split())}", "",
        f"**Why it might matter.** {' '.join(str(q['why_it_might_matter']).split())}", "",
        f"**What would make it unremarkable.** {' '.join(str(q['what_would_make_it_unremarkable']).split())}", ""]
        + ((["**The options the lead sets out, none chosen.**", ""] + [f"{chr(97 + i)}. {' '.join(str(o).split())}" for i, o in enumerate(q["options"])] + [""])
           if q.get("options") else []) + [
        "## How to answer", "",
        "One of four: `worth-confirming` (it goes to a confirming study); `try-instead` with the direction in words (the exploration "
        "goes on, with that as its next question); `not-interesting` with a reason (the exploration ends as a lead noted, which is not "
        "a failure); `needs-an-expert` with the kind of expertise wanted.", "", *how, "",
        f"For trying the tools out, typed (practice): {practice}" if route != sf.PRACTICE else "", ""])


def cmd_ask_so_what(x: Exploration, a) -> None:
    """An agent drafts the question a person is asked about a reviewed lead: what it shows, why it might matter, what would
    make it unremarkable. The answer is not this command's: `so-what` is a person's."""
    ev = x.events()
    x.started()
    on = lead_on_file(ev)
    if not on:
        raise Refused("no lead is recorded; a so what is asked about a lead")
    if not review_stands(ev):
        raise Refused("the lead as it stands has not been reviewed: a person is asked about a lead after a reviewer has picked holes in it")
    if str(getattr(a, "read_lead", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-lead` gives the sha256 of the lead.json the question is about, and the lead on file is {on['data']['json_sha']}")
    try:
        q = yaml.safe_load(Path(a.file).read_text())
    except (OSError, yaml.YAMLError) as err:
        raise Refused(f"the question file cannot be read as YAML ({err})")
    if not isinstance(q, dict) or not set(QUESTION_KEYS) <= set(q) or set(q) - set(QUESTION_KEYS) - set(QUESTION_OPTIONAL):
        raise Refused("the question file has these keys: " + ", ".join(QUESTION_KEYS) + ", and may have `options`: the ways on "
                      "the lead sets out for the person, none chosen")
    short = [k for k in QUESTION_KEYS if not isinstance(q[k], str) or len(q[k].split()) < 5]
    if short:
        raise Refused("each part of the question is a sentence or more, in words: " + ", ".join(short))
    if "options" in q and (not isinstance(q["options"], list) or len(q["options"]) < 2
                           or any(not isinstance(o, str) or len(o.split()) < 3 for o in q["options"])):
        raise Refused("`options` is a list of two or more ways on, each in words; leave the key out when the lead sets out none")
    lead = json.loads((x.d / "lead.json").read_text())
    n = count(ev, "so-what.asked") + 1
    out = x.d / "so-what"
    out.mkdir(exist_ok=True)
    dest = out / f"QUESTION-{n:03d}.md"
    dest.write_text(render_question(lead, q, x, last(ev, "review.verdict")))
    x.add(a.by, "so-what.asked", {"n": n, "file": f"so-what/{dest.name}", "sha": sf.sha_file(dest), "of_lead_version": on["data"]["version"],
                                  "of_lead_json_sha": on["data"]["json_sha"]})
    print(f"so-what question {n} written ({WAY}): so-what/{dest.name}. It is for a person; the answer is theirs (`explore.py so-what`), "
          "and no agent records it")


def cmd_so_what(x: Exploration, a) -> None:
    """A person's answer to a reviewed lead, as the merge of the so-what request the job that follows it records (`--record-merge`,
    under the platform's name), or typed for practice. The person's word told to the agent is `told-the-agent`."""
    ev = x.events()
    x.started()
    if breached(ev):
        raise Refused("this exploration is spoiled (set-aside data reached it); there is no lead to answer")
    if last(ev, "exploration.ended"):
        raise Refused("this exploration has ended; a so what is given on a reviewed lead before the end")
    on = lead_on_file(ev)
    if not on:
        raise Refused("no lead is recorded; a so what answers a lead")
    if not review_stands(ev):
        raise Refused("the lead as it stands has not been reviewed: a person answers a lead after a reviewer has picked holes in it")
    declared = so_what_declared(getattr(a, "factory", None))
    if getattr(a, "record_merge", None):
        answer, words, extra = merged_so_what(x, a, on, declared)
        route = SO_WHAT_PR
    else:
        if not str(a.by).startswith("human:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
            raise Refused("the so what is a person's answer, typed under human:<their id> for practice. An agent records it only as the "
                          "person told it (`told-the-agent`), never as its own")
        if not practice_so_what(a):
            raise Refused("on this factory a so what is " + ("the person's word to the agent, which the agent records in their words "
                          "(`told-the-agent`)" if declared.get("route") == TOLD_ROUTE else "the person's approval of a pull request an agent "
                          "wrote up from their words (`request-so-what`), which the job that follows the merge records and the platform "
                          "confirms (`verify-so-what`)") + ". Typed at a command line it is practice, and says so: add `--local-practice` to "
                          "try the tools out")
        if str(getattr(a, "read_lead", None) or "").strip().lower() != on["data"]["json_sha"]:
            raise Refused(f"`--read-lead` gives the sha256 of the lead.json you read (`status` prints it); the lead on file is {on['data']['json_sha']}")
        answer, said = answer_and_words(a)
        words, route, extra = next(iter(said.values()), ""), sf.PRACTICE, {}
    record_so_what(x, a.by, ev, on, answer, words, route, extra)


def record_so_what(x: Exploration, by: str, ev: list, on: dict, answer: str, words, route: str, extra: dict) -> dict:
    """The so what written into the log, however it came: its answer, its words, the lead and the question it answers, then what
    follows from it (a lead not interesting ends the exploration as a lead noted)."""
    if answer not in SO_WHAT:
        raise Refused(f"the answer is one of {', '.join(SO_WHAT)}")
    words = " ".join(str(words or "").split())
    if answer in SO_WHAT_NEEDS and len(words.split()) < 3:
        raise Refused(f"{answer} says its {SO_WHAT_NEEDS[answer]} in words (`--{SO_WHAT_NEEDS[answer]}`)")
    asked = [e for e in ev if e["kind"] == "so-what.asked" and e["data"]["of_lead_json_sha"] == on["data"]["json_sha"]]
    data = {"answer": answer, "of_lead_version": on["data"]["version"], "of_lead_json_sha": on["data"]["json_sha"], "route": route,
            "question": {k: asked[-1]["data"][k] for k in ("n", "file", "sha")} if asked else None}
    if answer in SO_WHAT_NEEDS:
        data[SO_WHAT_NEEDS[answer]] = words
    data.update(extra)
    e = x.add(by, "so-what.recorded", data)
    if answer == "not-interesting":
        x.add(by, "exploration.ended", {"outcome": "lead-noted", "summary": words, "so_what": {"seq": e["seq"], "hash": e["hash"]}})
    then = {"worth-confirming": "the analysis agent may end the exploration as a lead, and the coordinating agent may hand it over",
            "try-instead": f"the exploration goes on, with this as its next question: {words}. A new lead is reviewed and answered again",
            "not-interesting": "the exploration has ended as a lead noted: not a failure, and nothing is handed over",
            "needs-an-expert": f"the lead waits for someone with this expertise: {words}. Their so what, on the same lead, decides"}[answer]
    print(f"so what recorded ({WAY}): {answer}" + {sf.PRACTICE: " (practice: typed at a command line)",
                                                   TOLD_ROUTE: f" (told the agent by {extra.get('told_by')}; standing `{TOLD}`)"}.get(
              route, f" (the merge of pull request {(extra.get('merge') or {}).get('pull_request')}; standing `{sf.MERGE_FOUND}` until `verify-so-what`)")
          + f". Next: {then}")
    return e


def answer_and_words(a) -> tuple:
    """(the answer, its words as a mapping) from a command's options: one of the four answers, and the direction, reason or expertise
    that goes with it, in the person's words."""
    if a.answer not in SO_WHAT:
        raise Refused(f"the answer is one of {', '.join(SO_WHAT)}")
    need = SO_WHAT_NEEDS.get(a.answer)
    for k in set(SO_WHAT_NEEDS.values()) - {need}:
        if getattr(a, k, None):
            raise Refused(f"`--{k}` goes with {next(w for w, n in SO_WHAT_NEEDS.items() if n == k)}, not with {a.answer}")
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
    """The person's so what told to the agent in plain words, recorded by that agent in their words, with the name it was given:
    standing `told the agent`, which says exactly that and claims nothing about who spoke. It starts a confirming study's plan; the
    study's lock is still a pull request a person approves, verified with the platform."""
    ev = x.events()
    x.started()
    declared = so_what_declared(getattr(a, "factory", None))
    if declared.get("route") != TOLD_ROUTE:
        raise Refused(f"this factory takes the so what as {declared.get('route') or 'nothing it names'}, not as the person's word to the agent: "
                      + ("write it up with `request-so-what` for the person to approve" if declared.get("route") == SO_WHAT_PR else
                         "typed, with `so-what --local-practice`"))
    if not str(a.by).startswith("agent:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
        raise Refused("a so what told to the agent is recorded by that agent, under agent:<its name>; a person types none (typed, it is "
                      "`so-what --local-practice`)")
    on, _verdict = so_what_wanting(x, ev)
    if str(getattr(a, "read_lead", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-lead` gives the sha256 of the lead.json the person answered (`status` prints it); the lead on file is {on['data']['json_sha']}")
    told_by = " ".join(str(getattr(a, "told_by", None) or "").split())
    if not told_by or re.match(r"(?i)(human|agent|platform):", told_by):
        raise Refused("`--told-by` is the person's name or login in words, as they gave it (such as Dana Lee or dlee): it is shown as given "
                      "and checked by nothing, so it is no actor's id")
    answer, words = answer_and_words(a)
    record_so_what(x, a.by, ev, on, answer, next(iter(words.values()), ""), TOLD_ROUTE,
                   {"told_by": told_by, "in_words": person_words(a), "told_at": sf.now()})


# ---- the so what as a pull request: the person tells the agent, the agent writes it up, the person approves and merges
ANSWER_LEADS_TO = {
    "worth-confirming": "the lead goes to a confirming study: the exploration may end on it and be handed over",
    "try-instead": "the exploration goes on, with the direction as its next question; a new lead is reviewed and answered again",
    "not-interesting": "the exploration ends as a lead noted: not a failure, and nothing is handed over",
    "needs-an-expert": "the lead waits for someone with that expertise; their so what, on the same lead, decides"}


def figures_of_the_lead(lead: dict, x: Exploration) -> list:
    """The lead's figures, and the page of each notebook look it rests on, as the request binds them: [{file, caption, sha256, by}]."""
    figs = [{"file": f["file"], "caption": f["shows"], "sha256": sf.sha_file(x.d / f["file"]), "by": f.get("look") or "a look"} for f in lead.get("figures") or []]
    for e in x.events():
        if e["kind"] == "look.run" and e["data"]["id"] in (lead.get("evidence") or []):
            figs += [{"file": f["file"], "caption": f"the notebook page of {e['data']['id']}", "sha256": sf.sha_file(x.d / f["file"]), "by": e["data"]["id"]}
                     for f in e["data"].get("figures") or [] if str(f["file"]).endswith(PAGE) and f["file"] not in [g["file"] for g in figs]]
    return figs


def so_what_wanting(x: Exploration, ev: list) -> tuple:
    """(the lead on file, its review) when a person's so what may be written up for it now, or a refusal: the checks `so-what`
    makes, and that no so what stands on the lead as it stands (but one that asks for an expert, whose answer is still wanted)."""
    if breached(ev):
        raise Refused("this exploration is spoiled (set-aside data reached it); there is no lead to answer")
    if last(ev, "exploration.ended"):
        raise Refused("this exploration has ended; a so what is given on a reviewed lead before the end")
    on = lead_on_file(ev)
    if not on:
        raise Refused("no lead is recorded; a so what answers a lead")
    if not review_stands(ev):
        raise Refused("the lead as it stands has not been reviewed: a person answers a lead after a reviewer has picked holes in it")
    now = so_what_now(ev)
    if now is not None and now["data"]["answer"] != "needs-an-expert":
        raise Refused(f"a so what already stands on the lead as it stands ({now['data']['answer']}, by {now['actor']}): a new one is "
                      "asked on a new version of the lead, after its review")
    return on, last(ev, "review.verdict")


def so_what_manifest(x: Exploration, ev: list, answer: str, words: dict, in_words: str) -> dict:
    """What a so-what request binds, worked out from the files as they stand: the same exactly when nothing bound has changed."""
    on, verdict = so_what_wanting(x, ev)
    lead = json.loads((x.d / "lead.json").read_text())
    asked = [e for e in ev if e["kind"] == "so-what.asked" and e["data"]["of_lead_json_sha"] == on["data"]["json_sha"]]
    return {"schema": "science-factory/so-what-request/v1", "act": sf.SO_WHAT_ACT, "exploration": x.d.name, "id": x.started()["data"]["id"],
            "answer": answer, "words": words, "in_words": in_words,
            "lead": {"version": on["data"]["version"], "json_sha": sf.sha_file(x.d / "lead.json"), "md_sha": sf.sha_file(x.d / "lead.md")},
            "review": {"verdict": verdict["data"]["verdict"], "by": verdict["actor"], "file": verdict["data"]["file"],
                       "sha": sf.sha_file(x.d / verdict["data"]["file"])},
            "figures": {f["file"]: f["sha256"] for f in figures_of_the_lead(lead, x)},
            "question": {k: asked[-1]["data"][k] for k in ("n", "file", "sha")} if asked else None}


SO_WHAT_WRONG = {
    "worth-confirming": "If it is not worth it, a study spends fresh data and time on an unremarkable result.",
    "try-instead": "If the lead was worth confirming as it stands, it waits while the agent looks elsewhere.",
    "not-interesting": "If it mattered, the lead is dropped, and nobody else may pick it up.",
    "needs-an-expert": "Little: the lead waits for the expert, and their answer decides."}
ANSWER_LEADS_TO_SHORT = {
    "worth-confirming": "The lead goes to a confirming study.",
    "try-instead": "The agent explores your direction; a new lead is reviewed and asked again.",
    "not-interesting": "The exploration ends on the lead, noted; nothing is handed over.",
    "needs-an-expert": "The lead waits for that expert's so what."}


def so_what_top(x: Exploration, ev: list, m: dict, recommend: str, why: str, asked: list) -> list:
    """The layered top of a so-what request (common.layered_summary): the person's answer, what it leads to, what a wrong one costs."""
    lead = json.loads((x.d / "lead.json").read_text())
    summ, tried = lead.get("summary") or {}, lead.get("tried") or {}
    rv = m["review"]
    figs = [{"file": f, "caption": next((g["caption"] for g in figures_of_the_lead(lead, x) if g["file"] == f), f)} for f in m["figures"]]
    return sf.common.layered_summary(
        title=f"So what on {m['id']}: {m['answer']}",
        deciding=(f"Whether **{m['answer']}** is your answer on this lead: {sf.words_of(summ.get('looks_true') or lead.get('what_looks_true'), 20)}"),
        recommend=recommend, why=why,
        leads_to={"merge": ANSWER_LEADS_TO_SHORT[m["answer"]],
                  "change": "Nothing is decided; tell the agent what you meant.",
                  "close": "Nothing is decided; the lead waits for you."},
        wrong=SO_WHAT_WRONG[m["answer"]], asked=[("Your answer, in your words, as the agent took them down:", " ".join(m["in_words"].split()))] + list(asked),
        figures=figs, up="../",
        verdict=f"{rv['by']}, who did none of the exploring: {rv['verdict']}.",
        tried=(f"{tried.get('looks', 0)} looks run and logged, {tried.get('failed', 0)} failed, {tried.get('refused', 0)} refused at the fence."),
        depends_on=(f"{' '.join(str(summ.get('cannot_settle')).split())}" if summ.get("cannot_settle") else "What the lead rests on: "
                    + (", ".join(lead.get("evidence") or []) or "no look") + "."),
        record=[("The lead", "../lead.md"), (f"The review", f"../{rv['file']}"), ("What merging binds, by checksum", "manifest.json"),
                ("The exploration log", "../exploration-log.jsonl")])


def so_what_summary(x: Exploration, ev: list, m: dict) -> list:
    """The evidence summary of a so-what request: what a person is asked to approve, in plain words."""
    lead = json.loads((x.d / "lead.json").read_text())
    summ, tried = lead.get("summary") or {}, lead.get("tried") or {}
    need = SO_WHAT_NEEDS.get(m["answer"])
    rv = m["review"]
    try:
        review = (x.d / rv["file"]).read_text().strip()
    except OSError:
        review = "(the review's file could not be read)"
    out = [f"# The so what on {m['id']}: `{m['answer']}`", "",
           f"Merging this pull request is your so what on lead version {m['lead']['version']} of `{repo_path(x)}`. An agent wrote it "
           "up from what you said; approving and merging it says it is yours. Nothing is decided until then. The checksums are in "
           "`manifest.json` beside this file, and the required check says whether they still match the files.", "",
           f"**Your answer.** `{m['answer']}`" + (f", {need}: {m['words'][need]}" if need else "") + f". It leads to this: {ANSWER_LEADS_TO[m['answer']]}.", "",
           "**In your words, as the agent took them down.**", "", *[f"> {ln}" for ln in m["in_words"].splitlines() or [""]], "",
           "If these are not your words or not your answer, do not approve: say so on the pull request, and the agent writes it again.", "",
           "## The lead", ""]
    if summ:
        out += [f"**What looks true.** {' '.join(str(summ.get('looks_true')).split())}", "",
                f"**How strong the evidence is.** {' '.join(str(summ.get('how_strong')).split())}", "",
                f"**What it cannot settle.** {' '.join(str(summ.get('cannot_settle')).split())}", ""]
    out += [f"**The question.** {' '.join(str(lead.get('question')).split())}", "",
            f"**What looks true, in full.** {' '.join(str(lead.get('what_looks_true')).split())}", "",
            f"**How many things were tried.** {tried.get('looks', 0)} looks were run and logged, {tried.get('failed', 0)} of them failed, and "
            f"{tried.get('refused', 0)} more were refused at the fence (counted from the exploration log, not from memory). The lead rests on "
            + (", ".join(lead.get("evidence") or []) or "no look") + ".", "",
            "The whole lead is `../lead.md`.", "", "## Its figures: look at each one yourself", ""]
    figs = [{"file": f, "sha256": sha, "caption": next((g["caption"] for g in figures_of_the_lead(lead, x) if g["file"] == f), f), "by": "the exploration"}
            for f, sha in m["figures"].items()]
    out += sf.figures_in_words(figs)
    out += ["## The review", "", f"The reviewer, {rv['by']}, who did none of the exploring, found: **{rv['verdict']}** (`../{rv['file']}`).", "",
            *[f"> {ln}" for ln in review.splitlines()[:40]], "",
            "## What each answer leads to", ""]
    out += [("- **" if k == m["answer"] else "- ") + f"`{k}`" + (" (this one)** " if k == m["answer"] else " ") + v for k, v in ANSWER_LEADS_TO.items()]
    return out + [""]


def cmd_request_so_what(x: Exploration, a) -> None:
    """An agent writes up the so what a person told it, in their words, as a request: so-what-request/EVIDENCE.md, what the person
    is asked to approve, and manifest.json, what it binds. It records nothing as decided: the person's approval and merge of the
    pull request that carries it is the so what."""
    ev = x.events()
    x.started()
    declared = so_what_declared(getattr(a, "factory", None))
    if declared.get("route") != SO_WHAT_PR:
        raise Refused(f"this factory takes the so what as {declared.get('route')}, not as a pull request: "
                      + ("the agent records the person's word with `told-the-agent`" if declared.get("route") == TOLD_ROUTE else
                         "typed, with `so-what --local-practice`") + ". A group that wants the pull request says `route: pull-request` in factory.yaml")
    on, _verdict = so_what_wanting(x, ev)
    if str(getattr(a, "read_lead", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-lead` gives the sha256 of the lead.json the person answered (`status` prints it); the lead on file is {on['data']['json_sha']}")
    _answer, words = answer_and_words(a)
    in_words = person_words(a)
    recommend, why, asked = sf.recommendation_of(a)
    manifest = so_what_manifest(x, ev, a.answer, words, in_words)
    manifest.update(log_head={"seq": ev[-1]["seq"], "hash": ev[-1]["hash"]}, prepared={"by": a.by, "model": getattr(a, "model", None), "at": sf.now()},
                    protected_branch=declared.get("protected_branch"), repository=declared.get("repository"))
    manifest.update(recommendation={"recommend": recommend, "why": why}, asked=[{"question": q, "answer": w} for q, w in asked])
    msha, ssha = sf.write_request(x, SO_WHAT_REQUEST, sf.readable_top(so_what_top(x, ev, manifest, recommend, why, asked)) + so_what_summary(x, ev, manifest)[2:],
                                  manifest)
    x.add(a.by, "so-what.requested", {"manifest_sha": msha, "summary_sha": ssha, "answer": a.answer, "of_lead_version": on["data"]["version"],
                                      "of_lead_json_sha": on["data"]["json_sha"]})
    print(f"so-what request written ({WAY}): {repo_path(x)}/{SO_WHAT_REQUEST}/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). "
          "Nothing is decided: the person's approval and merge of the pull request that carries it is their so what")
    for line in sf.request_commands(x, sf.SO_WHAT_ACT, declared.get("protected_branch")):
        print(line)


def so_what_request_problems(x: Exploration, merged: dict | None = None) -> list:
    """Why a so-what request no longer matches the files it was made from, in plain words; empty when it does. With `merged` (its
    manifest as the merge commit holds it), the files here are held to that manifest, so the work tree cannot stand in for it."""
    if merged is None:
        try:
            asked = json.loads((x.d / SO_WHAT_REQUEST / "manifest.json").read_text())
            text = (x.d / SO_WHAT_REQUEST / "EVIDENCE.md").read_text()
        except (OSError, ValueError):
            return [f"the exploration holds no readable {SO_WHAT_REQUEST}/manifest.json and EVIDENCE.md: run `explore.py request-so-what`"]
        if asked.get("evidence_summary_sha") != sf.sha_text(text):
            return ["the evidence summary (EVIDENCE.md) is not the one the manifest names: it was edited after the request was written"]
    else:
        asked = merged
    if asked.get("exploration") != x.d.name or asked.get("act") != sf.SO_WHAT_ACT:
        return [f"the request is not a so-what request of this exploration ({x.d.name})"]
    try:
        here = so_what_manifest(x, x.events(), asked.get("answer"), asked.get("words") or {}, asked.get("in_words") or "")
    except Refused as r:
        return [str(r)]
    return sf.manifest_difference({k: v for k, v in asked.items() if k in here}, here)


def cmd_check_request(x: Exploration, a) -> None:
    """Does the so-what request still match the files? The required check of the pull request that carries it."""
    problems = so_what_request_problems(x)
    if problems:
        raise Refused("the so-what request does not match the files as they stand: " + "; ".join(problems[:8])
                      + ". Write it again (`explore.py request-so-what`), and have it approved as it then stands")
    print("so-what request: the manifest matches the files as they stand")


def merged_so_what(x: Exploration, a, on: dict, declared: dict) -> tuple:
    """(answer, words, what the log records of the merge) for a so what whose act was a pull request merged on the protected branch,
    recorded by the job that follows the merge under the platform's name, as the lock is (`sf.record_merged_act`): a merge found with
    git and the names that job handed over, standing `merge found, people not verified` until the platform is asked."""
    if not sf.PLATFORM_ACTOR.fullmatch(str(a.by)):
        raise Refused("a merged so what is recorded under the platform's name (`--by platform:github`), by the job that follows the merge; "
                      "the people who approved are read from the platform's record, not typed")
    if declared.get("route") != SO_WHAT_PR:
        raise Refused(f"this factory's so what is not a pull request (its route is {declared.get('route')}): nothing merged is recorded as one")
    sf.refuse_indirection(x, "recording the so what")
    rec = sf.platform_record(a.platform_record, sf.SO_WHAT_ACT, {sf.SO_WHAT_ACT: declared})
    if rec["merge_commit"] != a.record_merge:
        raise Refused("`--record-merge` names another commit than the platform's record of the merged pull request")
    branch = declared.get("protected_branch")
    if rec["branch"] != branch:
        raise Refused(f"the pull request was merged into `{rec['branch']}`; the definition names `{branch}` as the protected branch")
    methods = [str(m) for m in declared.get("merge_methods") or ["merge"]]
    problems, found = sf.merge_problems(x, {"commit": rec["merge_commit"], "branch": branch}, SO_WHAT_REQUEST, methods)
    if problems:
        raise Refused("the merge does not check out, so no so what is recorded: " + "; ".join(problems))
    stale = [str(r.get("login")) for r in rec["reviews"] if r.get("commit_id") and r.get("manifest_sha_at_review") not in (None, found["sha"])]
    if stale:
        raise Refused("the request changed after the approval of " + ", ".join(stale) + ": an approval covers the request as it stood")
    m = found["manifest"]
    differs = so_what_request_problems(x) or so_what_request_problems(x, merged=m)
    if differs:
        raise Refused("the files here are not the ones the merged request binds, so no so what is recorded: " + "; ".join(differs[:8]))
    answer = m.get("answer")
    merge = {"commit": rec["merge_commit"], "branch": branch, "ref_checked": found["ref"], "pull_request": rec["pull_request"], "url": rec["url"],
             "platform": rec["platform"], "merged_at": rec["merged_at"], "people": rec["people"], "manifest_sha": found["sha"],
             "approvals_asked": int(declared.get("approvals") or 1), "method": found["method"], "parents": found["parents"],
             "repository": m.get("repository") or declared.get("repository"),
             "people_source": "the file handed to this tool with --platform-record, on the machine where the command ran: not checked "
                              "with the platform, and no proof of who approved"}
    return answer, (m.get("words") or {}).get(SO_WHAT_NEEDS.get(answer, ""), ""), {"merge": merge, "in_words": m.get("in_words"),
                                                                                   "evidence": rec["url"]}


def so_what_request_waiting(ev: list):
    """The so-what request written for the lead as it stands, after its latest review, that no so what has answered yet, or None."""
    on = lead_on_file(ev)
    if not on:
        return None
    after = max([on["seq"]] + [e["seq"] for e in ev if e["kind"] in ("review.verdict", "so-what.recorded")])
    asked = [e for e in ev if e["kind"] == "so-what.requested" and e["seq"] > after and e["data"].get("of_lead_json_sha") == on["data"]["json_sha"]]
    return asked[-1] if asked else None


def so_what_harness(declared: dict):
    """The verifier of the harness the definition names for the so what, from this factory's own definition."""
    try:
        return sf.harness_of(str(declared.get("harness") or ""))
    except Refused:
        raise Refused("the definition names no harness for the so what that can ask a platform (`procedure.platform.harness`)")


def cmd_verify_so_what(x: Exploration, a) -> None:
    """Ask the platform about each so what that was a merged pull request, and record what it said, as a note of what was asked
    and when. Anybody may run it, at any time. What decides anything is the platform asked again where it is used."""
    ev = x.events()
    x.started()
    targets = [e for e in ev if e["kind"] == "so-what.recorded" and e["data"].get("route") == SO_WHAT_PR]
    if not targets:
        print("verify-so-what: nothing to ask the platform about: no so what here was a merged pull request (told the agent or typed "
              "ones are not asked about), or there is none")
        return
    for e in targets:
        data = so_what_ask_now(x, e, getattr(a, "factory", None))
        if not getattr(a, "report_only", False):
            x.add(a.by, "so-what.verification", data)
        print(f"so what at event {e['seq']} ({e['data']['answer']}): {data['result']}" + (", from a stand-in for the platform" if data.get("stand_in_for_the_platform") else "")
              + f"; standing {so_what_standing(ev, e, data)} ({sf.via_words(data)})" + (": " + "; ".join(data["problems"]) if data["problems"] else ""))
