# Part of tools/explore.py: the person's so what on a reviewed lead: the question, the answer, its standing. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("so_what")`), so every name here is the tool's and the tool's are its.

# ---- the person's so what on a reviewed lead -------------------------------
def so_what_declared(factory=None) -> dict:
    """The definition's `procedure.so_what` block: who answers, by which route (a pull request, a comment, or practice) and its
    fallback, and, on the platform, through which harness, for which repository, onto which branch and with how many
    approvals (the definition's `procedure.platform`)."""
    try:
        return common.so_what_declared(sf.definition_of(Path(factory or sf.FACTORY)))
    except (Refused, KeyError, TypeError, AttributeError):
        return {}


def so_what_standing(ev: list, e: dict | None, live: dict | None = None) -> str | None:
    """The standing of a so what: typed (practice); a merged pull request the job recorded (`merge found, people not
    verified`) or a comment it recorded (`comment recorded, person not verified`); or `verified`, and that only on the
    platform's answer asked now (`so_what_ask_now`): a verification in the log is a note of what was asked and when, and
    decides nothing."""
    if not e:
        return None
    route = e["data"].get("route")
    if route not in (COMMENT, SO_WHAT_PR):
        return sf.PRACTICE
    return sf.VERIFIED if sf.counts(live) else (COMMENT_FOUND if route == COMMENT else sf.MERGE_FOUND)


def so_what_ask_now(x: "Exploration", e: dict | None, factory=None) -> dict | None:
    """The platform, asked now about the merged pull request or the comment a so what was recorded from: the answer, or None
    for a typed so what. A merge is asked about as the lock is (`sf.verify_act`, with the folder so-what-request/)."""
    if not e or e["data"].get("route") not in (COMMENT, SO_WHAT_PR):
        return None
    key = (str(x.d), e["hash"], "so-what")
    if sf.LIVE is not None and key in sf.LIVE:
        return sf.LIVE[key]
    declared = so_what_declared(factory)
    if e["data"]["route"] == SO_WHAT_PR:
        try:
            got = sf.verify_act(x, x.events(), e, sf.SO_WHAT_ACT, Path(factory or sf.FACTORY))
        except (Refused, KeyError, TypeError, ValueError) as r:
            got = {"act": sf.SO_WHAT_ACT, "of": {"seq": e["seq"], "hash": e["hash"]}, "result": sf.NOT_CHECKED, "problems": [str(r)], "told": {},
                   "asked": [], "stand_in_for_the_platform": sf.PLATFORM_CALL is not None}
        got = {**got, "asked_now_at": sf.now()}
        if sf.LIVE is not None:
            sf.LIVE[key] = got
        return got
    c = e["data"].get("comment") or {}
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
    m = d.get("merge") or {}
    return (f"{d['answer']}" + (f" ({SO_WHAT_NEEDS[d['answer']]}: {words})" if words else "") + f", by {e['actor']}"
            + (f" (the comment's author as the job recorded it: {d['comment']['author']}"
               + (", confirmed by the platform asked now" if st == sf.VERIFIED else ", not confirmed by the platform") + ")" if d.get("comment") else "")
            + (f" (pull request {m.get('pull_request')}, merged as {str(m.get('commit'))[:12]}; approved, as the job recorded it, by "
               + ", ".join((m.get("people") or {}).get("approved") or ["nobody named"])
               + (", confirmed by the platform asked now" if st == sf.VERIFIED else ", not confirmed by the platform") + ")" if m else "")
            + (f" (in their words: \"{d['in_words']}\")" if d.get("in_words") else "")
            + f", on lead version {d['of_lead_version']}; standing: {st}" + (", asked now" if d.get("comment") or m else "")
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
    declared = so_what_declared()
    route = declared.get("route")
    comment = ["```", "so-what: worth-confirming", f"exploration: {rel}", f"lead: {sha[:16]}", "```", "",
               "with `direction:`, `reason:` or `expertise:` on its own line for the other three."]
    practice = (f"`uv run tools/explore.py so-what --exploration {rel} --by human:<you> --answer worth-confirming --read-lead {sha} "
                "--local-practice`.")
    if route == SO_WHAT_PR:
        how = ["**Tell the agent your answer, in your own words.** The agent writes it up as a pull request: your answer and your words "
               "first, then the lead, its figures and the review. You read it, approve it and merge it, and the merge is your so what. "
               "You type no path and no checksum.", "",
               "## For the agent", "",
               "Take the person's answer and their words as they said them, and write the request (it records nothing as decided):", "",
               "```", f"uv run tools/explore.py request-so-what --exploration {rel} --by agent:<you> --model <model> --answer <answer> "
               f"--in-words \"<what the person said>\" --read-lead {sha}", "```", "",
               "with `--direction`, `--reason` or `--expertise` in their words for the other three answers. Then push it by the commands "
               "the tool prints; the pull request is the person's to approve and merge. Never record the answer yourself."]
        if declared.get("fallback") == COMMENT:
            how += ["", "Only where that route cannot be used: a person's comment on the tracking issue with these lines, which the job "
                    "that follows the comment records:", ""] + comment
    elif route == COMMENT:
        how = ["On the platform, as a comment on the tracking issue, with these lines (the job that follows the comment records it):", ""] + comment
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


def permission_of(path, login: str) -> str:
    """The comment author's permission on the repository, from the platform's answer the job was handed
    (repos/{owner}/{repo}/collaborators/{login}/permission): `admin`, `maintain` or `write` makes the account one of the
    repository's people. Membership is decided here and never by `author_association`, which the platform shows a job's token
    with less in it (an owner whose membership of the organization is private is shown as a contributor: G7)."""
    if not path:
        raise Refused("the job hands the platform's answer about the comment's author's permission on the repository "
                      "(`--author-permission`, the JSON of repos/OWNER/REPO/collaborators/LOGIN/permission): that, and not the comment's "
                      "`author_association`, says whether the author belongs to the repository")
    try:
        got = json.loads(Path(path).read_text())
    except (OSError, ValueError, TypeError):
        raise Refused("`--author-permission` names the JSON of the platform's answer about the author's permission; it could not be read")
    user = got.get("user") if isinstance(got, dict) and isinstance(got.get("user"), dict) else {}
    if str(user.get("login") or "").casefold() != login.casefold():
        raise Refused(f"the platform's answer about permission is about {user.get('login') or 'nobody it names'}, not the comment's author {login}")
    said = [str(got.get(k) or "") for k in ("role_name", "permission")]
    if not any(v in PERMITTED for v in said):
        raise Refused(f"the comment's author ({login}) does not belong to the repository: the platform gives the permission "
                      f"`{said[1] or 'none'}` (role `{said[0] or 'none'}`), and a so what is the word of an account with write, maintain "
                      "or admin")
    return next(v for v in said if v in PERMITTED)


def comment_answer(path: Path, x: Exploration, on: dict, declared: dict, permission_path=None) -> tuple:
    """(answer, words, comment) from the comment the job that follows a comment was handed, as the platform's API gives it, with
    the platform's answer about its author's permission. The names in it are what the job was handed: the so what stands as
    `comment recorded, person not verified` until the platform is asked."""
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
    permission = permission_of(permission_path, login)
    if not repo or not str(rec.get("html_url") or "").startswith(f"https://github.com/{repo}/issues/") or not isinstance(rec.get("id"), int):
        raise Refused(f"the comment is not an issue comment of the repository the definition names ({repo or 'none is named'}), with its number")
    if fields.get("exploration", "").rstrip("/").rpartition("/")[2] not in (x.d.name, x.started()["data"]["id"]):
        raise Refused(f"the comment names the exploration `{fields.get('exploration')}`, not this one ({x.d.name})")
    lead = fields.get("lead", "").lower()
    if not re.fullmatch(r"[0-9a-f]{12,64}", lead) or not on["data"]["json_sha"].startswith(lead):
        raise Refused(f"the comment names the lead `{lead or 'nothing'}`; the lead on file is {on['data']['json_sha'][:16]}: a so what is for "
                      "the words the person read, and these are not them")
    answer = fields.get("so-what", "")
    comment = {"platform": "github", "id": rec["id"], "url": rec["html_url"], "author": login, "permission": permission,
               "association_shown": rec.get("author_association"),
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
    extra = {}
    if getattr(a, "record_merge", None):
        answer, words, extra = merged_so_what(x, a, on, declared)
        comment, route = None, SO_WHAT_PR
    elif getattr(a, "record_comment", None):
        if not sf.PLATFORM_ACTOR.fullmatch(str(a.by)):
            raise Refused("a so what that was a comment is recorded under the platform's name (`--by platform:github`), by the job that "
                          "follows the comment; the person is read from the platform's record, not typed")
        if declared.get("route") not in (COMMENT, SO_WHAT_PR) or (declared.get("route") == SO_WHAT_PR and declared.get("fallback") != COMMENT):
            raise Refused("this factory takes no so what as a comment: its route is " + str(declared.get("route"))
                          + " and it names no `fallback: comment`")
        answer, words, comment = comment_answer(Path(a.record_comment), x, on, declared, getattr(a, "author_permission", None))
        route = COMMENT
    else:
        if not str(a.by).startswith("human:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
            raise Refused("the so what is a person's answer, under human:<their id>. An agent drafts the question (`ask-so-what`) and "
                          "never records the answer, by any route")
        if not practice_so_what(a):
            raise Refused("on this factory a so what is the person's approval and merge of a pull request an agent wrote up from their words "
                          "(`request-so-what`), which the job that follows the merge records (`so-what --record-merge`) and the platform "
                          "confirms (`verify-so-what`); or, as a fallback, a comment on the tracking issue. Typed at a command line it is "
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
    data.update(extra)
    e = x.add(a.by, "so-what.recorded", data)
    if answer == "not-interesting":
        x.add(a.by, "exploration.ended", {"outcome": "lead-noted", "summary": words, "so_what": {"seq": e["seq"], "hash": e["hash"]}})
    then = {"worth-confirming": "the analysis agent may end the exploration as a lead, and the coordinating agent may hand it over",
            "try-instead": f"the exploration goes on, with this as its next question: {words}. A new lead is reviewed and answered again",
            "not-interesting": "the exploration has ended as a lead noted: not a failure, and nothing is handed over",
            "needs-an-expert": f"the lead waits for someone with this expertise: {words}. Their so what, on the same lead, decides"}[answer]
    print(f"so what recorded ({WAY}): {answer}" + (" (practice: typed at a command line)" if route == sf.PRACTICE else
                                                   f" (a comment by {comment['author']}; standing `{COMMENT_FOUND}` until `verify-so-what`)" if route == COMMENT else
                                                   f" (the merge of pull request {extra['merge']['pull_request']}; standing `{sf.MERGE_FOUND}` until `verify-so-what`)")
          + f". Next: {then}")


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
    on, _verdict = so_what_wanting(x, ev)
    if str(getattr(a, "read_lead", None) or "").strip().lower() != on["data"]["json_sha"]:
        raise Refused(f"`--read-lead` gives the sha256 of the lead.json the person answered (`status` prints it); the lead on file is {on['data']['json_sha']}")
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
    in_words = str(getattr(a, "in_words", None) or "").strip()
    if len(in_words.split()) < 3:
        raise Refused("`--in-words` is what the person said, in their own words, as they said it: the pull request shows it first, so "
                      "they can see that the answer is theirs")
    recommend, why, asked = sf.recommendation_of(a)
    declared = so_what_declared()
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
    """Ask the platform about each so what that was a comment, and record what it said, as a note of what was asked and
    when. Anybody may run it, at any time. What decides anything is the platform asked again where it is used."""
    ev = x.events()
    x.started()
    targets = [e for e in ev if e["kind"] == "so-what.recorded" and e["data"].get("route") in (COMMENT, SO_WHAT_PR)]
    if not targets:
        print("verify-so-what: nothing to ask the platform about: every so what here was typed (practice), or there is none")
        return
    for e in targets:
        data = so_what_ask_now(x, e, getattr(a, "factory", None))
        if not getattr(a, "report_only", False):
            x.add(a.by, "so-what.verification", data)
        print(f"so what at event {e['seq']} ({e['data']['answer']}): {data['result']}" + (", from a stand-in for the platform" if data.get("stand_in_for_the_platform") else "")
              + f"; standing {so_what_standing(ev, e, data)} ({sf.via_words(data)})" + (": " + "; ".join(data["problems"]) if data["problems"] else ""))
