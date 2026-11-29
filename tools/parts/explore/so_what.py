# Part of tools/explore.py: the person's so what on a reviewed lead: the question, the answer, its standing. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("so_what")`), so every name here is the tool's and the tool's are its.

# ---- the person's so what on a reviewed lead -------------------------------
def so_what_declared(factory=None) -> dict:
    """The definition's `procedure.so_what` block: who answers, by which route, and, for a comment, through which harness and
    for which repository (the definition's `procedure.platform`)."""
    try:
        return common.so_what_declared(sf.definition_of(Path(factory or sf.FACTORY)))
    except (Refused, KeyError, TypeError, AttributeError):
        return {}


def so_what_standing(ev: list, e: dict | None, live: dict | None = None) -> str | None:
    """One of the three standings of a so what: typed (practice), a comment the job recorded, or a comment the platform
    confirmed, and that last only on the platform's answer asked now (`so_what_ask_now`): a verification in the log is a
    note of what was asked and when, and decides nothing."""
    if not e:
        return None
    if e["data"].get("route") != COMMENT:
        return sf.PRACTICE
    return sf.VERIFIED if sf.counts(live) else COMMENT_FOUND


def so_what_ask_now(x: "Exploration", e: dict | None, factory=None) -> dict | None:
    """The platform, asked now about the comment a so what was recorded from: the answer, or None for a typed so what."""
    if not e or e["data"].get("route") != COMMENT:
        return None
    key = (str(x.d), e["hash"], "so-what")
    if sf.LIVE is not None and key in sf.LIVE:
        return sf.LIVE[key]
    c = e["data"].get("comment") or {}
    declared = so_what_declared(factory)
    try:
        mod, block = so_what_harness(declared)
        got = sf.platform_answer("comment", {"repository": declared.get("repository"), "id": c.get("id"), "author": c.get("author"),
                                             "body_sha256": c.get("body_sha256")}, mod, block)
    except (Refused, KeyError, TypeError, ValueError) as r:
        got = {"result": sf.NOT_CHECKED, "problems": [str(r)], "told": {}, "asked": [], "stand_in_for_the_platform": sf.PLATFORM_CALL is not None}
    got = {"of": {"seq": e["seq"], "hash": e["hash"], "comment": c.get("id")}, "repository": declared.get("repository"), **got,
           "asked_now_at": sf.now()}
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
    return (f"{d['answer']}" + (f" ({SO_WHAT_NEEDS[d['answer']]}: {words})" if words else "") + f", by {e['actor']}"
            + (f" (the comment's author as the job recorded it: {d['comment']['author']}"
               + (", confirmed by the platform asked now" if st == sf.VERIFIED else ", not confirmed by the platform") + ")" if d.get("comment") else "")
            + f", on lead version {d['of_lead_version']}; standing: {st}" + (", asked now" if d.get("comment") else "")
            + (f" ({note})" if note else ""))


def so_what_problems(ev: list) -> list:
    """Why the lead as it stands may not go to a confirming study: no person said it is worth confirming."""
    now = so_what_now(ev)
    if now is None:
        return ["no person has said that the lead as it stands is worth confirming (`explore.py so-what`, a person's answer after the "
                "review; an agent may draft the question with `ask-so-what` and never records the answer)"]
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


def render_question(lead: dict, q: dict, x: Exploration, verdict: dict) -> str:
    sha = sf.sha_file(x.d / "lead.json")
    rel = os.path.relpath(x.d, Path.cwd()) if x.d.is_relative_to(Path.cwd()) else str(x.d)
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
        "a failure); `needs-an-expert` with the kind of expertise wanted.", "",
        "On the platform, as a comment on the tracking issue, with these lines (the job that follows the comment records it):", "",
        "```", "so-what: worth-confirming", f"exploration: {rel}", f"lead: {sha[:16]}", "```", "",
        "with `direction:`, `reason:` or `expertise:` on its own line for the other three. For trying the tools out, typed (practice): "
        f"`uv run tools/explore.py so-what --exploration {rel} --by human:<you> --answer worth-confirming --read-lead {sha} --local-practice`.", ""])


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


def comment_answer(path: Path, x: Exploration, on: dict, declared: dict) -> tuple:
    """(answer, words, comment) from the comment the job that follows a comment was handed, as the platform's API gives it. The names
    in it are what the job was handed: the so what stands as `comment recorded, person not verified` until the platform is asked."""
    try:
        rec = json.loads(Path(path).read_text())
    except (OSError, ValueError, TypeError):
        raise Refused("`--record-comment` names the JSON of the comment as the platform gives it (its issues/comments API); it could not be read")
    if not isinstance(rec, dict):
        raise Refused("the comment is not a mapping in the platform's shape")
    body = str(rec.get("body") or "")
    fields = {}
    for ln in body.splitlines():
        k, sep, v = ln.partition(":")
        k = k.strip().lower()
        if sep and k in ("so-what", "exploration", "lead", *SO_WHAT_NEEDS.values()) and k not in fields:
            fields[k] = v.strip()
    first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
    user = rec.get("user") if isinstance(rec.get("user"), dict) else {}
    login, repo = str(user.get("login") or ""), str(declared.get("repository") or "")
    if not first.lower().startswith("so-what:"):
        raise Refused("the comment does not begin with a line `so-what: <answer>`, so it is no so what")
    if user.get("type") != "User" or not login or login.endswith("[bot]"):
        raise Refused("the platform does not call the comment's author a user: an app or a bot gives no person's so what")
    if str(rec.get("author_association") or "") not in ("OWNER", "MEMBER", "COLLABORATOR"):
        raise Refused("the comment's author does not belong to the repository, so the comment is no so what of this factory's people")
    if not repo or not str(rec.get("html_url") or "").startswith(f"https://github.com/{repo}/issues/") or not isinstance(rec.get("id"), int):
        raise Refused(f"the comment is not an issue comment of the repository the definition names ({repo or 'none is named'}), with its number")
    if fields.get("exploration", "").rstrip("/").rpartition("/")[2] not in (x.d.name, x.started()["data"]["id"]):
        raise Refused(f"the comment names the exploration `{fields.get('exploration')}`, not this one ({x.d.name})")
    lead = fields.get("lead", "").lower()
    if not re.fullmatch(r"[0-9a-f]{12,64}", lead) or not on["data"]["json_sha"].startswith(lead):
        raise Refused(f"the comment names the lead `{lead or 'nothing'}`; the lead on file is {on['data']['json_sha'][:16]}: a so what is for "
                      "the words the person read, and these are not them")
    answer = fields.get("so-what", "")
    comment = {"platform": "github", "id": rec["id"], "url": rec["html_url"], "author": login, "association": rec["author_association"],
               "created_at": rec.get("created_at"), "body_sha256": sf.sha_text(body),
               "people_source": "the comment the job was handed, on the machine where the command ran: not checked with the platform"}
    return answer, fields.get(SO_WHAT_NEEDS.get(answer, ""), ""), comment


def cmd_so_what(x: Exploration, a) -> None:
    """A person's answer to a reviewed lead: worth-confirming, try-instead (with a direction), not-interesting (with a reason)
    or needs-an-expert (with the kind of expertise). No agent records it: typed, it is practice; on the platform it is a
    person's comment on the tracking issue, which the job that follows the comment records here."""
    ev = x.events()
    start = x.started()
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
    if getattr(a, "record_comment", None):
        if not sf.PLATFORM_ACTOR.fullmatch(str(a.by)):
            raise Refused("a so what that was a comment is recorded under the platform's name (`--by platform:github`), by the job that "
                          "follows the comment; the person is read from the platform's record, not typed")
        answer, words, comment = comment_answer(Path(a.record_comment), x, on, declared)
        route = COMMENT
    else:
        if not str(a.by).startswith("human:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
            raise Refused("the so what is a person's answer, under human:<their id>. An agent drafts the question (`ask-so-what`) and "
                          "never records the answer, by any route")
        if not practice_so_what(a):
            raise Refused("on this factory a so what is a person's comment on the tracking issue, which the job that follows the comment "
                          "records (`so-what --record-comment`) and the platform confirms (`verify-so-what`). Typed at a command line it is "
                          "practice, and says so: add `--local-practice` to try the tools out")
        if str(getattr(a, "read_lead", None) or "").strip().lower() != on["data"]["json_sha"]:
            raise Refused(f"`--read-lead` gives the sha256 of the lead.json you read (`status` prints it); the lead on file is {on['data']['json_sha']}")
        answer, comment, route = a.answer, None, sf.PRACTICE
        words = getattr(a, SO_WHAT_NEEDS.get(a.answer, "") or "direction", None) if a.answer in SO_WHAT_NEEDS else None
        for k in set(SO_WHAT_NEEDS.values()) - {SO_WHAT_NEEDS.get(a.answer)}:
            if getattr(a, k, None):
                raise Refused(f"`--{k}` goes with {next(w for w, n in SO_WHAT_NEEDS.items() if n == k)}, not with {a.answer}")
    if answer not in SO_WHAT:
        raise Refused(f"the answer is one of {', '.join(SO_WHAT)}")
    words = " ".join(str(words or "").split())
    if answer in SO_WHAT_NEEDS and len(words.split()) < 3:
        raise Refused(f"{answer} says its {SO_WHAT_NEEDS[answer]} in words (`--{SO_WHAT_NEEDS[answer]}`, or a line `{SO_WHAT_NEEDS[answer]}:` in the comment)")
    asked = [e for e in ev if e["kind"] == "so-what.asked" and e["data"]["of_lead_json_sha"] == on["data"]["json_sha"]]
    data = {"answer": answer, "of_lead_version": on["data"]["version"], "of_lead_json_sha": on["data"]["json_sha"], "route": route,
            "question": {k: asked[-1]["data"][k] for k in ("n", "file", "sha")} if asked else None}
    if answer in SO_WHAT_NEEDS:
        data[SO_WHAT_NEEDS[answer]] = words
    if comment:
        data["comment"] = comment
    e = x.add(a.by, "so-what.recorded", data)
    if answer == "not-interesting":
        x.add(a.by, "exploration.ended", {"outcome": "lead-noted", "summary": words, "so_what": {"seq": e["seq"], "hash": e["hash"]}})
    then = {"worth-confirming": "the analysis agent may end the exploration as a lead, and the coordinating agent may hand it over",
            "try-instead": f"the exploration goes on, with this as its next question: {words}. A new lead is reviewed and answered again",
            "not-interesting": "the exploration has ended as a lead noted: not a failure, and nothing is handed over",
            "needs-an-expert": f"the lead waits for someone with this expertise: {words}. Their so what, on the same lead, decides"}[answer]
    print(f"so what recorded ({WAY}): {answer}" + (" (practice: typed at a command line)" if route == sf.PRACTICE else
                                                   f" (a comment by {comment['author']}; standing `{COMMENT_FOUND}` until `verify-so-what`)")
          + f". Next: {then}")


def so_what_harness(declared: dict):
    """The verifier of the harness the definition names for the so what, from this factory's own definition."""
    try:
        return sf.harness_of(str(declared.get("harness") or ""))
    except Refused:
        raise Refused("the definition names no harness for the so what that can ask a platform (`procedure.platform.harness`)")


def cmd_verify_so_what(x: Exploration, a) -> None:
    """Ask the platform about each so what that was a comment, and record what it said, as a note of what was asked and
    when. Anybody may run it, at any time. What decides anything is the platform asked again where it is used."""
    ev = x.events()
    x.started()
    targets = [e for e in ev if e["kind"] == "so-what.recorded" and e["data"].get("route") == COMMENT]
    if not targets:
        print("verify-so-what: nothing to ask the platform about: every so what here was typed (practice), or there is none")
        return
    for e in targets:
        data = so_what_ask_now(x, e, getattr(a, "factory", None))
        if not getattr(a, "report_only", False):
            x.add(a.by, "so-what.verification", data)
        print(f"so what at event {e['seq']} ({e['data']['answer']}): {data['result']}" + (", from a stand-in for the platform" if data.get("stand_in_for_the_platform") else "")
              + f"; standing {so_what_standing(ev, e, data)} ({sf.via_words(data)})" + (": " + "; ".join(data["problems"]) if data["problems"] else ""))
