# Part of tools/sf.py: the two acts by people: standings, requests, the registration's evidence, a merge recorded, verification, the unblinding. Not a tool and not a module of its own: sf.py runs this file from its source
# text in its own globals at the place it stood (`_part("acts")`), so every name here is the tool's and the tool's are its.

# ---- the two acts by people: a request, then a merged pull request ------------------
PRACTICE = "practice"            # the act was typed at a command line: for trying things out, the examples and the self-tests
PULL_REQUEST = "pull-request"    # the act was a pull request approved and merged on a protected branch
MERGE_FOUND = "approved on GitHub, not checked"  # git here shows a merge of the request on the named branch: all git can show
VERIFIED = "verified"            # what the platform said when asked: it confirmed the pull request, the approvals and the branch
APPROVED_CHECKED = "approved and checked"  # the standing that answer gives the act: people approved it, and GitHub said so
STANDINGS = (PRACTICE, MERGE_FOUND, APPROVED_CHECKED)  # the standings of a registration, a sign-off or a retry, shown wherever one is shown
TOLD_ROUTE = "told-the-agent"   # a steer (the decision) or a knowledge acceptance the person told the agent in plain words, which it recorded
TOLD = "told the agent"         # its standing: it says exactly that, and claims nothing about who spoke; nothing irreversible rests on it
LOCAL = "local"                 # local mode: the act was made on this machine by a process that could write the acts ledger (harnesses/local/)
CONFIRMED_HERE = "approved on this machine"  # the ledger holds the act's entry; it claims nothing about anyone else verifying
CONFIRMED_NO_KERNEL = "approved on this machine; the agent's sandbox is not enforced by the kernel here"
LOCAL_CONFIRMED = (CONFIRMED_HERE, CONFIRMED_NO_KERNEL)
ALL_STANDINGS = (PRACTICE, TOLD, MERGE_FOUND, APPROVED_CHECKED, CONFIRMED_HERE)  # the five, as docs/WORDS.md and AGENTS.md name them
SANDBOX_NAMES = {"landlock": "Landlock (Linux)", "seatbelt": "Seatbelt (macOS)"}  # the kernel backend a ledger entry names
NOT_IN_LEDGER = "not in this machine's ledger"  # a local act the ledger does not hold: it counts for nothing
REFUTED, NOT_CHECKED = "refuted", "not checked"  # the two other results of a verification; neither is a pass
PLATFORM_CALL = None  # a stand-in for the harness's own call to the platform. Only a self-test sets it, inside its own process:
#                       no option, file or environment variable does, because any of those would be local evidence again.
#                       An answer a stand-in gives is marked as a stand-in's wherever it goes, and counts as `verified`
#                       only while STAND_INS_COUNT is true, which only the self-tests of these tools set.
STAND_INS_COUNT = False
LIVE = None  # within one command, each act is asked about once ({(study, event, act): answer}); None outside a command
NO_BYTECODE = "/dev/null/sf-no-bytecode" if os.name == "posix" else os.path.join(tempfile.gettempdir(), "sf-no-bytecode")
# a finding's required first line, by how its registration stands, in the scientist's words (factory version 0.48.0; a finding attached
# before keeps the words it was attached with)
UNVERIFIED_WORDS = ("ACTS NOT VERIFIED: when this was written, the registration of this study's plan was a merge found with git on one "
                    "machine, and the people who approved it had not been verified with the platform. `sf.py status` says how it stands now.")
LOCAL_WORDS = ("LOCAL: this study's approvals were made on one machine, outside the agent's sandbox, and kept in its record of approvals; "
               "nobody else has verified them.")
PRACTICE_WORDS = ("PRACTICE REGISTRATION: this study's plan was registered from a command line, not by an approved pull request. It is a "
                  "practice run and cannot close as a signed finding.")
ROUTES = ("in a real study the {act} is a pull request: `sf.py request-{act}` writes the request into the study, a person approves "
          "and merges it on the protected branch, and the merge is recorded with `sf.py record-{act} --record-merge` (the workflow in "
          "factory/harnesses/github does that), and the people who approved are verified with the platform (`sf.py verify-acts`). "
          "To try the tools out, `sf.py record-{act} --local-practice --by human:<id> --evidence URL` "
          "records it from the command line; a study whose {act} was typed says so everywhere and never closes as a signed finding. "
          "In local mode (`harness: local`), the person runs one short command in a terminal of their own (`uv run tools/sf.py register`, "
          "`sign-off` or `retry-unblinding`), which asks them on that terminal")


def acts_declared(factory: Path) -> dict:
    """The two acts as the factory declares them (factory.yaml, procedure.acts_by_people), each pull request with the
    platform it is carried and asked about by (procedure.platform) in it."""
    return common.acts_declared(definition_of(Path(factory)))


RETRY_ACT = "retry"  # a person's retry of an unblinding whose fetch failed and left nothing behind, when it is a pull request


def act_rules(factory: Path, act: str) -> dict:
    """How the factory declares one act by people: the registration or the sign-off (`acts_by_people`), each a pull request with
    the platform's fields in it, local or practice, or the knowledge acceptance (`procedure.knowledge_acceptance`), told to the
    agent or practice."""
    if act == RETRY_ACT:  # a person's retry of an unblinding whose fetch failed: carried, recorded and verified as the registration is
        act = "registration"
    if act == "acceptance":  # the responsible scientist's acceptance of drafts into the wiki (`procedure.knowledge_acceptance`), read as the decision is
        return common.acceptance_declared(definition_of(Path(factory)))
    return acts_declared(factory).get(act) or {}


def request_commands(study: "Study", act: str, protected_branch: str | None, factory=None) -> list:
    """The exact commands for the agent's route of a request written in `study` (common.agent_route), with paths from the top
    of the repository, never paths of this machine. In local mode: the one command the person runs in a terminal of their own."""
    if act in ("registration", "sign-off", RETRY_ACT) and local_declared(factory):
        return ["Local mode: tell the person the request is ready. They run this in a terminal of their own, in the repository, outside "
                "the agent's session; it shows them the summary and asks them there (the agent's sandbox cannot write the ledger, "
                "so it refuses inside it):", f"  {PLAIN_COMMAND[act]}"]
    repo = repo_of(study)
    d = study.d.resolve()
    folder = d.relative_to(repo).as_posix() if repo is not None and d.is_relative_to(repo) else study.d.name
    title = {"registration": "Request to register the plan", "sign-off": "Request to sign off",
             RETRY_ACT: "Request to retry a failed unblinding"}[act] + f": {study.d.name}"
    return common.agent_route(folder, title, f"agent/{act}-{study.d.name}", f"{folder}/{act}-request/EVIDENCE.md", protected_branch)


# ---- local mode: the acts ledger ------------------------------------------------
def local_harness(factory=None) -> dict:
    """The local harness's own file (factory/harnesses/local/harness.yaml), or {}."""
    try:
        return yaml.safe_load((Path(factory or FACTORY) / "harnesses" / "local" / "harness.yaml").read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}


def local_declared(factory=None) -> bool:
    """Is this factory in local mode: its platform's harness `local`, and its registration a local act?"""
    try:
        spec = definition_of(Path(factory or FACTORY))
    except Refused:
        return False
    plat = ((spec.get("procedure") or {}).get("platform") or {})
    return plat.get("harness") == "local" and (acts_declared(Path(factory or FACTORY)).get("registration") or {}).get("route") == LOCAL


def ledger_file(study, factory=None) -> Path:
    """The acts ledger: at the top of the repository that holds the study, or of its workspace when none does."""
    rel = ((local_harness(factory).get("ledger") or {}).get("path")) or "acts/ledger.jsonl"
    return (repo_of(study) or Path(study.d).resolve().parent.parent) / rel


def ledger_entries(path: Path) -> tuple:
    """(the ledger's entries, why its chain does not hold or None): each entry names the one before by hash."""
    entries, prev = common.json_lines(path, keep_unreadable=False) if Path(path).is_file() else [], "genesis"
    for i, x in enumerate(entries):
        body = {k: v for k, v in x.items() if k != "hash"}
        if x.get("prev") != prev or x.get("hash") != sha_text(json.dumps(body, sort_keys=True)):
            return entries[:i], f"the ledger's chain breaks at entry {i}: it was edited"
        prev = x["hash"]
    return entries, None


def local_answer(study, e: dict, factory=None) -> dict:
    """The ledger, read now, about one local act: {"local": True, "standing", "ledger", "entry", "problems"}."""
    path = ledger_file(study, factory)
    entries, broken = ledger_entries(path)
    entry = next((x for x in entries if x.get("study") == study.d.name and x.get("act") == e["kind"]
                  and x.get("event") == {"seq": e["seq"], "hash": e["hash"]}), None)
    standing = NOT_IN_LEDGER if entry is None else CONFIRMED_HERE if (entry.get("guard") or {}).get("backend") else CONFIRMED_NO_KERNEL
    kept_by = (((entry or {}).get("guard") or {}).get("backend") or None)
    return {"local": True, "of": {"seq": e["seq"], "hash": e["hash"]}, "result": standing, "standing": standing, "ledger": str(path), "entry": entry,
            "sandbox": SANDBOX_NAMES.get(kept_by, kept_by) if kept_by else None,
            "problems": ([broken] if broken else []) + ([] if entry else [f"the ledger ({path}) holds no entry for this act"])}


def open_ledger(study, factory=None):
    """The ledger, open to append: the proof that this process is outside the agent's sandbox, which may read it and never
    write it. Refused, with nothing recorded, where it cannot be written."""
    path = ledger_file(study, factory)
    try:
        path.parent.mkdir(exist_ok=True)
        return path, path.open("a", encoding="utf-8")
    except OSError as err:
        raise Refused(f"this machine's record of approvals cannot be written here ({err.strerror}): this command is running inside the "
                      "agent's sandbox, which may read it and never write it. A person approves in a terminal of their own, outside the "
                      "agent's session. Nothing was recorded")


def record_local_act(study, a, kind: str, data: dict, factory=None, entry_too=None) -> dict:
    """A registration, a sign-off or a retry made by the person on this machine (local mode): the ledger is opened first, so a command
    inside the agent's sandbox writes nothing; then the event, then the ledger's entry naming it by sequence and hash.
    `entry_too(entries)` gives what else the entry keeps, from the ledger as it stands (a registration's random value)."""
    if not str(a.by).startswith("human:") or str(a.by).lower() in PLACEHOLDER_ACTORS:
        raise Refused(f"`--local` is a person's act, under human:<their id>; {a.by} is not. An agent writes the request and never the act")
    if not local_declared(factory):
        raise Refused("`--local` is for a factory in local mode (`harness: local` in `procedure.platform`, and the acts `route: local`); "
                      "this one's acts follow its platform's route")
    path, f = open_ledger(study, factory)
    with f:
        entries, broken = ledger_entries(path)
        if broken:
            raise Refused(f"{broken}; nothing was recorded. Restore the ledger from where it was anchored, or start a new one with a record of why")
        e = study.append(a.by, kind, {**data, "route": LOCAL})
        guard = sandbox.ledger_guard()
        entry = {"at": now(), "act": kind, "study": study.d.name, "event": {"seq": e["seq"], "hash": e["hash"]}, "by": a.by,
                 "guard": {"backend": guard["backend"], "version": guard["version"]}, "prev": entries[-1]["hash"] if entries else "genesis",
                 **((entry_too(entries) if entry_too else None) or {})}
        entry["hash"] = sha_text(json.dumps(entry, sort_keys=True))
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    # what the person reads (factory version 0.48.0): short sentences; the one checksum is the one they post, on its own line, with why
    print(f"Recorded on this machine (standing: {CONFIRMED_HERE if guard['backend'] else CONFIRMED_NO_KERNEL}). "
          + (f"The agent's sandbox here is the kernel's ({SANDBOX_NAMES[guard['backend']]}), so the agent could not have made it."
             if guard["backend"] else sandbox.NO_KERNEL_GUARD + "."))
    for line in common.post_this(entry["hash"], "To be able to show later when you did this, post this checksum anywhere that keeps "
                                                "dates, such as a remote repository or OSF:"):
        print(line)
    return e


def random_proposal_of(study, plan: dict) -> Path | None:
    """The proposal of the held-out data where it is a random hold-out, or None."""
    rel = ((plan.get("data") or {}).get("held_out") or {}).get("held_out_data")
    if rel is None or held_out_tool().load(study.path(rel)).get("kind") != "random":
        return None
    return study.path(rel)


def local_registration_entries(study, entries: list) -> list:
    """The ledger's entries of this study's local registrations, oldest first."""
    return [x for x in entries if x.get("study") == study.d.name and x.get("act") == "registration.recorded"]


def first_local_value(study, entries: list):
    """The ledger entry of this study's first local registration that made a random value, or None: the value every draw of its random
    held out comes from, so a second local registration does not draw again."""
    return next((x for x in local_registration_entries(study, entries) if re.fullmatch(r"[0-9a-f]{64}", str((x.get("random_hold_out") or {}).get("value")))), None)


def local_random_value(study, plan: dict):
    """For a local registration, what its ledger entry keeps about a random hold-out, as a function of the ledger as it stands: a value
    made now from the operating system, outside the agent's sandbox, the first time; after that, the entry it is drawn from."""
    proposal = random_proposal_of(study, plan)
    if proposal is None:
        return None

    def kept(entries: list) -> dict:
        first = first_local_value(study, entries)
        if first:
            return {"random_hold_out": {"drawn_from_entry": first["hash"], "proposal_sha256": sha_file(proposal)}}
        return {"random_hold_out": {"value": secrets.token_hex(32), "proposal_sha256": sha_file(proposal)}}
    return kept


def route_of(event: dict | None) -> str | None:
    """How a registration or a sign-off in the log was made: `practice`, `pull-request`, or None when there is none. An act
    that names no route (the tools always name one) is taken as practice, the least an act can be."""
    if not event:
        return None
    return event["data"].get("route") or PRACTICE


def is_act_by_people(e: dict) -> bool:
    """Is a registration, a sign-off or a retry in the log recorded the way an act by people is? Typed: a person's name and
    an https link. From a merge: the platform as the actor, the merge commit, and at least one person who approved."""
    d = e["data"]
    if d.get("route") == LOCAL:
        return e["actor"].startswith("human:")
    if d.get("route") == PULL_REQUEST:
        merge = d.get("merge") or {}
        return bool(PLATFORM_ACTOR.fullmatch(e["actor"]) and re.fullmatch(r"[0-9a-f]{40,64}", str(merge.get("commit")))
                    and (merge.get("people") or {}).get("approved"))
    return e["actor"].startswith("human:") and evidence_ok(d.get("evidence"))


def verifications_of(ev: list, e: dict) -> list:
    """The verifications in the log that are about one registration or sign-off, oldest first. Each is a note of what was asked
    and when; none is evidence by itself, because anything on this machine can write a log entry."""
    return [v for v in ev if v["kind"] == "act.verification" and v["seq"] > e["seq"] and (v["data"].get("of") or {}).get("hash") == e["hash"]]


def last_answer(ev: list, e: dict):
    """The last verification of an act recorded in the log in which the platform gave an answer (verified or refuted).
    It is shown as what was said when last asked, and decides nothing."""
    decisive = [v for v in verifications_of(ev, e) if v["data"].get("result") in (VERIFIED, REFUTED)]
    return decisive[-1] if decisive else None


def counts(answer) -> bool:
    """Does an answer given now make an act `approved and checked`? Only the platform's own `verified`, from the program that asks it
    in a process of its own; a stand-in's counts only inside the self-tests of these tools."""
    return (isinstance(answer, dict) and answer.get("result") == VERIFIED
            and (not answer.get("stand_in_for_the_platform") or STAND_INS_COUNT))


def standing_of(ev: list, e: dict | None, live: dict | None = None) -> str | None:
    """The standing of a registration or a sign-off: `practice` (typed at a command line), `approved on GitHub, not checked` (a
    merge of the request found with git, which says nothing about people) or `verified`, and that only when `live`, the
    platform's answer asked now (`ask_now`), confirms the act. Nothing in the log moves an act past the second standing:
    not the file of names handed to `--record-merge`, not the log entry made from it, and not a verification recorded
    earlier, which is a note of what was asked and when."""
    if not e:
        return None
    if route_of(e) == LOCAL:
        return (live or {}).get("standing") or NOT_IN_LEDGER
    if route_of(e) != PULL_REQUEST:
        return PRACTICE
    return APPROVED_CHECKED if counts(live) else MERGE_FOUND


def last_checked(ev: list, e: dict | None) -> str | None:
    """For a display that does not ask the platform now: what the log says the platform answered when last asked, in
    words that say it was not asked again. Nothing that decides anything reads this."""
    v = last_answer(ev, e) if e else None
    if v is None or v["data"].get("result") != VERIFIED:
        return None
    return (f"verified when last checked at {v['at']}; not re-checked now (as the log records it, by {v['actor']}: a note of what was "
            "asked, which anybody with the account could have written; the standing shown is what the platform says now)")


def via_words(answer: dict | None) -> str:
    """How the platform was asked, in a few words: the host."""
    via = (answer or {}).get("via") or {}
    if (answer or {}).get("stand_in_for_the_platform"):
        return "by a stand-in for the platform in a self-test, not the platform"
    if not via:
        return "the platform was not asked"
    return f"at {via.get('host')}"


def ask_now(study: "Study", ev: list, e: dict | None, act: str, factory=None) -> dict | None:
    """The platform, asked now about one registration or sign-off recorded from a merge (`verify_act`): the answer, or None for
    an act that was typed (practice) or not made. Within one command each act is asked once."""
    if e and route_of(e) == LOCAL:
        return local_answer(study, e, factory)
    if not e or route_of(e) != PULL_REQUEST:
        return None
    key = (str(study.d), e["hash"], act)
    if LIVE is not None and key in LIVE:
        return LIVE[key]
    try:
        data = verify_act(study, ev, e, act, Path(factory or FACTORY))
    except Refused as r:
        data = {"act": act, "of": {"seq": e["seq"], "hash": e["hash"]}, "result": NOT_CHECKED, "problems": [str(r)], "told": {}, "asked": [],
                "stand_in_for_the_platform": PLATFORM_CALL is not None}
    data["asked_now_at"] = now()
    if LIVE is not None:
        LIVE[key] = data
    return data


def live_acts(study: "Study", ev: list | None = None, factory=None) -> dict:
    """{act: the platform's answer asked now, or None}, for the last registration and the last sign-off."""
    ev = study.events() if ev is None else ev
    last = lambda kind: next((e for e in reversed(ev) if e["kind"] == kind), None)  # noqa: E731
    return {"registration": ask_now(study, ev, last("registration.recorded"), "registration", factory),
            "sign-off": ask_now(study, ev, last("sign-off.recorded"), "sign-off", factory)}


def live_for(live: dict | None, e: dict | None) -> dict | None:
    """The answer asked now that is about this very event, or None."""
    for v in (live or {}).values():
        if e and isinstance(v, dict) and (v.get("of") or {}).get("hash") == e["hash"]:
            return v
    return None


def standings(ev: list, live: dict | None = None) -> dict:
    """{act: its standing, or None when the act is not made}, for the last registration and the last sign-off, on the answers
    asked now (`live_acts`); with none, an act recorded from a merge is at most `approved on GitHub, not checked`."""
    last = lambda kind: next((e for e in reversed(ev) if e["kind"] == kind), None)  # noqa: E731
    live = live or {}
    return {"registration": standing_of(ev, last("registration.recorded"), live.get("registration")),
            "sign-off": standing_of(ev, last("sign-off.recorded"), live.get("sign-off"))}


def finding_line(ev: list, status: str | None = None, live: dict | None = None) -> str:
    """The first line of a finding wherever the tool shows one: how its two acts stand now, on the platform's answers
    asked now, and so whether it is signed. Given the log check's status, it never says signed of a study the log check
    does not call signed."""
    st = standings(ev, live)
    sig = next((e for e in reversed(ev) if e["kind"] == "sign-off.recorded"), None)
    if PRACTICE in st.values():
        return PRACTICE_WORDS
    said = f"registration: {st['registration'] or 'not made'}; sign-off: {st['sign-off'] or 'not made'}"
    if sig and sig["data"].get("decision") == "signed" and st["registration"] in LOCAL_CONFIRMED and st["sign-off"] in LOCAL_CONFIRMED:
        return (f"SIGNED ON THIS MACHINE, LOCAL ({said}): the person made both acts here, outside the agent's sandbox, and this machine's "
                "ledger holds them. Nobody else has verified it.")
    if sig and sig["data"].get("decision") == "signed" and st["registration"] == APPROVED_CHECKED and st["sign-off"] == APPROVED_CHECKED:
        if status is not None and not status.startswith(SIGNED):
            return f"NOT SIGNED: both acts are verified ({said}), and the log check says: {status}."
        return (f"SIGNED ({said}): the platform, asked now, confirmed the people who approved the registration and the sign-off "
                f"(the registration asked {via_words((live or {}).get('registration'))}; the sign-off asked {via_words((live or {}).get('sign-off'))}).")
    if sig and sig["data"].get("decision") == "declined":
        return f"NOT SIGNED: the responsible scientist declined ({said})."
    if sig is None:
        return f"NOT SIGNED: the responsible scientist has not decided ({said})."
    return (f"NOT SIGNED, AWAITING VERIFICATION ({said}). An act that the platform does not confirm when asked now rests on git on one "
            "machine, which shows a merge and nothing about people; `sf.py verify-acts` asks the platform, with a token and a network.")


def log_history_problems(study: Study) -> list:
    """Every version of the study log in a commit reachable from what is checked out is a beginning of the log as it
    is now: a log rewritten and committed again (N13) fails here, because the earlier commit still holds the earlier
    log. What this cannot see is a history that was itself rewritten (an amended or rebased commit); a protected
    branch refuses that push, and the log's head at the registration is pinned in the merged request, which a verification
    compares."""
    try:
        top = git("-C", str(study.d), "rev-parse", "--show-toplevel")
        if top is None or top.returncode != 0 or not study.log.exists():
            return []
        root = Path(top.stdout.strip()).resolve()
        rel = study.log.resolve().relative_to(root).as_posix()
        revs = git("-C", str(root), "log", "--format=%H", "-n", "300", "HEAD", "--", rel)
        now_ = study.log.read_text()
        for commit in (revs.stdout.split() if revs is not None and revs.returncode == 0 else []):
            then = git("-C", str(root), "show", f"{commit}:{rel}")
            if then is not None and then.returncode == 0 and not now_.startswith(then.stdout):
                return [f"the study log as it was committed in {commit[:12]} is not a beginning of the study log here: the log was "
                        "rewritten after that commit (and committed again, if the last commit agrees with it)"]
    except (OSError, ValueError):
        return []
    return []


def repo_of(study: Study) -> Path | None:
    top = git("-C", str(study.d), "rev-parse", "--show-toplevel")
    return Path(top.stdout.strip()).resolve() if top and top.returncode == 0 and top.stdout.strip() else None


def one_scientist(where, factory=None) -> bool:
    """Is the repository that holds `where` (a study, an exploratory study or a queue) one scientist's (common.audience)? Then the
    scientist-facing words say "approved by you" and name no standing unless something does not check out."""
    root = (repo_of(where) or where.d) if hasattr(where, "d") else Path(where)
    try:
        said = settings_values(factory)["audience"]
    except Refused:
        said = None  # a layer that breaks a rule is said where the settings are read for what they change; the words fall back to CODEOWNERS
    return common.audience(root, said) == "one-scientist"


def manifest_now(study: Study, plan: dict, ev: list, factory: Path, act: str) -> dict:
    """What a request binds, worked out from the files as they stand: every checksum the act would bind. Two
    manifests are the same exactly when nothing bound has changed."""
    request = request_of(ev)
    definition = definition_stamp(Path(factory))
    out = {"schema": "science-factory/act-request/v1", "act": act, "study": study.d.name,
           "plan_sha": study.plan_sha(), "code": study.code_hashes(plan),
           "request": {"file": request["file"], "sha": sha_file(study.d / request["file"])} if request else None,
           # this repository's own knowledge base is read in place and accepts pages while a request waits, so the registration records
           # it (cmd_registration) and a request does not bind it
           "definition": {k: definition[k] for k in ("sha256", "files", "version", "models", "skills", "tools")},
           "held_out": held_out_block(plan), "uv_environments": study.uv_environments() if uses_uv(plan) else {},
           # what the registration freezes (factory version 0.52.0): the science settings of the request, carried with it and approved with it
           "settings": (frozen_settings(study) if act != "registration" else None) or science_settings(study, factory),
           # the study's library as it stands (factory version 0.53.0): what the plan cites and the works' roles, bound with the request
           "library": library_sha(study),
           # the study's design (factory version 0.61.0): its name, where it comes from and its checksum, bound with the request
           "design": design_bound(study, plan, factory)}
    fresh = ((plan.get("data") or {}).get("held_out") or {}).get("held_out_data")
    if fresh is not None:  # the proposal and, for a random hold-out, its seed: a change to either after the request shows
        f = study.path(fresh)
        out["held_out_data"] = {"file": fresh, "sha256": sha_file(f), "seed_sha256": sha_file(held_out_tool().seed_path(f))}
    rel = release_of(ev)
    if rel:  # the cut-off and the working data as it stands: a file changed after the request shows in the required check
        out["release"] = {"name": rel["name"], "cut_off": rel["cut_off"], "working": {w["file"]: sha_file(study.d / w["file"]) for w in rel["working"]}}
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    steps = [plan["tests"][t] for t in FREE_TESTS] + list(plan.get("dry_runs") or [])
    if act != "registration":
        steps += [plan["tests"][t] for t in HELD_OUT_TESTS if t in plan["tests"]]
    out["figures"] = {**{f["file"]: sha_file(study.d / f["file"]) for f in ((start or {}).get("data") or {}).get("exploration_figures") or []},
                      **{f["file"]: sha_file(study.path(f["file"])) for st in steps for f in figures_declared(st) if sha_file(study.path(f["file"]))}}
    if act == "registration":
        out["output-records"] = {t: sha_file(study.path(plan["tests"][t]["output_record"])) for t in FREE_TESTS}
        out["output-records"].update({f"dry-run:{r['id']}": sha_file(study.path(r["output_record"])) for r in plan.get("dry_runs") or [] if r.get("output_record")})
    else:
        att = attached_finding(ev)
        out["finding"] = {"file": att["data"]["file"], "sha": sha_file(study.d / att["data"]["file"])} if att else None
        out["verdicts"] = {e["data"]["file"]: sha_file(study.d / e["data"]["file"]) for e in ev if e["kind"] == "review.verdict"}
        out["decision"] = None  # filled in by the request
    return out


def manifest_difference(asked: dict, now_: dict) -> list:
    """In plain words, what differs between the manifest a request carries and the files as they stand."""
    out = []
    for key in sorted(set(asked) | set(now_)):
        a_, b_ = asked.get(key), now_.get(key)
        if a_ == b_ or key in ("log_head", "prepared", "decision", "settings"):
            continue
        if key == "code" and isinstance(a_, dict) and isinstance(b_, dict):
            out += ["a bound file: " + d for d in code_difference(a_, b_)] or ["the study tool itself"]
        elif key == "definition" and isinstance(a_, dict) and isinstance(b_, dict):
            out.append(f"the factory (the request binds version {a_.get('version')}, sha256 {str(a_.get('sha256'))[:16]}; "
                       f"here it is version {b_.get('version')}, sha256 {str(b_.get('sha256'))[:16]})")
        elif key == "design":
            out.append(f"the study's design (the request binds {design_said(a_)}; here it is {design_said(b_)})")
        elif isinstance(a_, dict) and isinstance(b_, dict):
            out += [f"{key}: {k}" for k in sorted(set(a_) | set(b_)) if a_.get(k) != b_.get(k)]
        else:
            out.append({"plan_sha": "the analysis plan"}.get(key, key))
    return out


def definition_change_summary(registered: dict, factory: Path) -> list:
    """What changed in the factory since a registration, in the validator's own words when the registered tree can still be
    found in this repository's history; otherwise what the registration's own stamp shows (a model, a skill)."""
    root = Path(factory).resolve()
    stamp = definition_stamp(root, {"data": {"definition": registered}})
    lines = [r for r in stamp["remarks"] if "not the factory the registration recorded" not in r and "not this factory's own" not in r]
    tool = definition_tool()
    top = git("-C", str(root), "rev-parse", "--show-toplevel")
    if top is not None and top.returncode == 0 and top.stdout.strip():
        repo = Path(top.stdout.strip()).resolve()
        rel = root.relative_to(repo).as_posix() if root.is_relative_to(repo) else None
        log = git("-C", str(repo), "log", "--format=%H", "-n", "100", "--", rel) if rel else None
        for commit in (log.stdout.split() if log is not None and log.returncode == 0 else []):
            tmp = Path(tempfile.mkdtemp(prefix="sf-definition-"))
            try:
                done = common.git("-C", str(repo), "archive", "--format=tar", commit, rel, policy="names", names=passed_names(),
                                  stdin=subprocess.DEVNULL)
                if done.returncode != 0:
                    continue
                import io
                import tarfile
                with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
                    tar.extractall(tmp, filter="data")
                if tool.tree_checksum(tmp / rel)["sha256"] == registered.get("sha256"):
                    return [str(x) for x in tool.summary(tmp / rel, root)][:40] + lines
            except (OSError, ValueError, KeyError):
                continue
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    return lines + ["the registered tree was not found in this repository's history, so the validator's summary of the change could not "
                    "be made here: run `tools/check_factory.py --summary OLD NEW` on the two trees"]


def merge_problems(study: Study, merge: dict, request_folder: str, methods=None) -> tuple:
    """Check, with git alone and offline, the merge a registration or a sign-off cites: (problems, what was found or None).
    The commit exists; it lies on the named branch's own line of commits (its first parents) and is reachable from
    HEAD; it has the shape of a merge method that is allowed; it brought the request in; and the request's manifest
    is in it. The shapes: `merge` is a commit with two parents, the request the same in the commit and in its second
    parent and absent or different in its first, so the request came in from the merged branch and from nowhere
    else. `squash` is a commit with one parent that brought the request in, which git cannot tell from an ordinary
    commit, so it is accepted only where the factory lists it. A rebase merge is never accepted: it rewrites the
    approved commits. `methods` is what is allowed (default: what the act recorded, or `merge`).
    All of this is local evidence. A clone can make every part of it by itself, a branch with the protected
    branch's name included, so passing it gives the standing `approved on GitHub, not checked` and nothing more:
    git cannot say who approved the pull request, that there was one, or that the branch is protected."""
    repo = repo_of(study)
    if repo is None:
        return ["the study is not in a git work tree, so the merge the act cites cannot be checked"], None
    commit, branch = str(merge.get("commit") or ""), str(merge.get("branch") or "")
    if not re.fullmatch(r"[0-9a-f]{40,64}", commit):
        return ["the act cites no merge commit by its full checksum"], None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,200}", branch) or ".." in branch:
        return ["the act names no protected branch"], None
    g = lambda *words: git("-C", str(repo), *words)  # noqa: E731
    ok = lambda done: done is not None and done.returncode == 0  # noqa: E731
    if not ok(g("cat-file", "-e", commit + "^{commit}")):
        return [f"the merge commit {commit[:12]} is not in this repository"], None
    refs = [r for r in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}") if ok(g("rev-parse", "--verify", "--quiet", r))]
    if not refs:
        return [f"this clone has no branch `{branch}` (neither origin/{branch} nor a local one): fetch it"], None
    ref = refs[0]
    problems = []
    line = g("rev-list", "--first-parent", ref)
    if not ok(line) or commit not in line.stdout.split():
        problems.append(f"the commit {commit[:12]} is not on the branch `{branch}` ({ref}): it is not one of that branch's own "
                        "commits (its first parents), so it was not merged there")
    if not ok(g("merge-base", "--is-ancestor", commit, "HEAD")):
        problems.append(f"the merge commit {commit[:12]} is not reachable from what is checked out here (HEAD): check out the "
                        f"protected branch `{branch}` at or after the merge")
    listed = g("rev-list", "--parents", "-n", "1", commit)
    parents = (listed.stdout.split()[1:] if ok(listed) else [])
    method = {2: "merge", 1: "squash"}.get(len(parents))
    allowed = [str(m) for m in (methods or [merge.get("method") or "merge"])]
    if method is None:
        problems.append(f"the commit {commit[:12]} has {len(parents)} parents: a merge of a pull request has two (a merge commit), or one (a "
                        "squash merge, where the factory allows it)")
    elif method not in allowed and method == "squash":
        problems.append(f"the commit {commit[:12]} has one parent: it is an ordinary commit, not a merge. A merge of a pull request has two "
                        "parents, the protected branch as it was and the request's branch. A squash merge also has one parent and git "
                        "cannot tell it from an ordinary commit, so it counts only where the factory lists it (`merge_methods: [merge, "
                        "squash]`), and then only as far as the platform confirms it. A rebase merge is not accepted")
    elif method not in allowed:
        problems.append(f"the commit {commit[:12]} is a merge commit with two parents, and this act allows only: " + ", ".join(allowed))
    rel = (study.d / request_folder / "manifest.json").relative_to(repo).as_posix()
    shown = bytes_at(repo, commit, rel)
    if shown is None:
        problems.append(f"the merge commit {commit[:12]} does not hold the request's manifest ({rel})")
        return problems, None
    before = bytes_at(repo, f"{commit}^1", rel)
    if before is not None and before == shown:
        problems.append(f"the commit {commit[:12]} did not bring this request in or change it: the manifest was already there, "
                        "unchanged, in the commit before it on the branch")
    if method == "merge":
        merged = bytes_at(repo, f"{commit}^2", rel)
        if merged is None or merged != shown:
            problems.append(f"the request in the merge commit {commit[:12]} is not the request on the branch it merged (its second parent): "
                            "the request did not come in from the merged branch, or the merge itself changed it")
    try:
        manifest = json.loads(shown.decode("utf-8"))
    except ValueError:
        problems.append("the manifest in the merge commit is not JSON")
        return problems, None
    summary_rel = (study.d / request_folder / "EVIDENCE.md").relative_to(repo).as_posix()
    form = "sha256" if len(commit) == 64 else "sha1"
    evidence = bytes_at(repo, commit, summary_rel)
    return problems, {"manifest": manifest, "sha": sha_bytes(shown), "ref": ref, "method": method, "parents": parents,
                      "files": {"manifest": {"path": rel, "blob": common.blob_id(shown, form)},
                                "evidence": {"path": summary_rel, "blob": common.blob_id(evidence, form) if evidence is not None else None}}}


def bytes_at(repo: Path, commit: str, rel: str) -> bytes | None:
    """The bytes of a file at a commit, as git holds them, or None."""
    try:
        done = common.git("--no-optional-locks", "-C", str(repo), "cat-file", "blob", f"{commit}:{rel}", policy="names",
                          names=passed_names(), stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return done.stdout if done.returncode == 0 else None


def platform_record(path, act: str, declared: dict) -> dict:
    """The file handed to `--record-merge`, read and held to what the factory declares for the act: it says the
    pull request was merged, and that enough people other than its author approved it. On the platform the recording
    job writes this file from the platform's own record. On any other machine it is a file like any other, and
    whoever runs the command can write it by hand: so the names in it are recorded as what the tool was handed, the
    act stands as `approved on GitHub, not checked`, and only `sf.py verify-acts`, which asks the platform itself,
    moves it further."""
    try:
        rec = json.loads(Path(path).read_text())
    except (OSError, ValueError, TypeError):
        raise Refused("`--platform-record` names the JSON file the recording job wrote from the platform's own record of the "
                      "merged pull request (factory/harnesses/github/record_act.py writes it); it could not be read")
    need = int((declared.get(act) or {}).get("approvals") or 1)
    author, approved = str(rec.get("author") or ""), [str(x.get("login") if isinstance(x, dict) else x) for x in rec.get("approved") or []]
    others = sorted({x for x in approved if x and x.casefold() != author.casefold()})
    if not rec.get("merged") or not re.fullmatch(r"[0-9a-f]{40,64}", str(rec.get("merge_commit") or "")):
        raise Refused("the platform's record does not say the pull request was merged, with its merge commit")
    if not author or len(others) < need:
        raise Refused(f"the platform's record shows {len(others)} approving review(s) by people other than the pull request's author "
                      f"({author or 'unknown'}); the factory asks for {need} for the {act}. An author's own approval does not count")
    if not PLATFORM_ACTOR.fullmatch("platform:" + str(rec.get("platform") or "")):
        raise Refused("the platform's record does not name the platform (such as github)")
    return {"platform": rec["platform"], "pull_request": rec.get("pull_request"), "url": rec.get("url"), "merge_commit": rec["merge_commit"],
            "branch": rec.get("base"), "merged_at": rec.get("merged_at"),
            "people": {"author": author, "approved": others, "merged_by": rec.get("merged_by"),
                       **({"merged_by_type": rec["merged_by_type"]} if rec.get("merged_by_type") else {})},
            "reviews": [x for x in rec.get("approved") or [] if isinstance(x, dict)]}


def practice_declared(factory: Path, act: str) -> bool:
    """Does the factory itself declare this act as practice (`route: practice`)? Then every study made under it
    is a practice study, with no flag needed, and says so."""
    try:
        return (acts_declared(factory).get(act) or {}).get("route") == PRACTICE
    except Refused:
        return False


def refuse_typed_act(a, act: str, factory: Path) -> None:
    if not (getattr(a, "local_practice", False) or Study.default_route == PRACTICE or practice_declared(factory, act)):
        raise Refused(ROUTES.format(act=act))


def write_request(study: Study, folder: str, summary: list, manifest: dict, by: str) -> tuple:
    study.check_actor(by)
    study.check_writer(by)  # before any file: a refused model leaves no request behind
    out = study.d / folder
    out.mkdir(exist_ok=True)
    text = "\n".join(summary).rstrip() + "\n"
    (out / "EVIDENCE.md").write_text(text)
    manifest = {**manifest, "evidence_summary_sha": sha_text(text)}
    body = json.dumps(manifest, indent=1, sort_keys=True, default=str) + "\n"
    (out / "manifest.json").write_text(body)
    return sha_text(body), sha_text(text)


def from_the_request(study: Study, ev: list) -> dict:
    """What a request that came from an exploratory study's hand-over says about the exploring and its review."""
    req = request_of(ev)
    try:
        text = (study.d / req["file"]).read_text() if req else ""
    except OSError:
        text = ""
    def pick(*labels):  # the hand-over's labels, in the scientist's words since 0.48.0 and the factory's before
        return next((ln.split("**", 2)[2].strip() for ln in text.splitlines() for label in labels
                     if ln.startswith(f"**{label}.**") or (label.endswith("?") and ln.startswith(f"**{label}**"))), None)
    told, inside = [], False
    for ln in text.splitlines():  # what the scientist told the agent during the exploratory study, as the hand-over wrote it
        if ln.startswith("## "):
            inside = ln.strip() == f"## {common.TOLD}"
        elif inside and ln.startswith("- *") and "* " in ln[3:]:
            q, _, ans = ln[3:].partition("* ")
            told.append((f"In the exploratory study: {q}", ans.strip()))
    return {"estimate": pick("The estimate"), "how_it_was_found": pick("How it was found"), "review_of_the_preliminary_result": pick("The review of the preliminary result", "The review of the preliminary result"),
            "decision": pick("Is it worth testing?", "The decision"),
            "fit": pick("The fit note"), "text": text, "told": told}


def conds_text(conds: list) -> str:
    return " and ".join(f"{c['field']} {c['op']} {c['value']}" for c in conds)


def explorations_of(study: Study, plan: dict | None, ev: list) -> list:
    """The exploratory studies a study comes from, however it was started: the one its hand-over names; one whose folder holds the
    proposal of the held-out data the plan names, or whose start hold that proposal out, byte for byte; and one whose working
    files are files the study binds. Looked for beside the study, in the workspace's `explorations/` folder, and up from
    the proposal. Each as {"dir", "how"}."""
    found = {}

    def is_exploration(d: Path) -> bool:
        return (d / "exploration-log.jsonl").is_file()
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    came = ((start or {}).get("data") or {}).get("from_exploration")
    if came and came.get("path_from_study"):
        d = Path(os.path.normpath(study.d / came["path_from_study"]))
        if is_exploration(d):
            found[str(d.resolve())] = "the study was started from its hand-over"
    held = ((plan or {}).get("data") or {}).get("held_out") or {}
    prop = study.path(held["held_out_data"]).resolve() if held.get("held_out_data") else None
    candidates = []
    for base in {study.d.parent, study.d.parent.parent / "explorations", study.d.parent.parent}:
        with contextlib.suppress(OSError):
            candidates += [d for d in sorted(base.iterdir()) if d.is_dir() and is_exploration(d)]
    if prop is not None:
        for up in list(prop.parents)[:4]:
            if is_exploration(up):
                found.setdefault(str(up.resolve()), f"the plan's proposal of the held-out data ({held['held_out_data']}) is in its folder")
                candidates.append(up)
    binds = set((study.code_hashes(plan).values()) if plan else ()) | {w["sha256"] for w in (release_of(ev) or {}).get("working") or []}
    prop_sha = sha_file(prop) if prop is not None and prop.is_file() else None
    for d in dict.fromkeys(c.resolve() for c in candidates):
        try:
            first = Study._parse((d / "exploration-log.jsonl").read_text())[0]
        except (OSError, IndexError, Refused):
            continue
        sa = (first.get("data") or {}).get("held_out") or {}
        if prop_sha and (sa.get("held_out_data") or {}).get("sha256") == prop_sha:
            found.setdefault(str(d), "its start held out the proposal of the held-out data the plan names")
        mine = {b.get("sha256") for b in sa.get("bound") or []}
        for place in (sa.get("working") or {}).get("places") or []:
            q = Path(os.path.normpath(d / place))
            if q.is_file():
                mine.add(sha_file(q))
        if binds & {m for m in mine if m}:
            found.setdefault(str(d), "the study binds working data that it explored")
    return [{"dir": k, "how": v} for k, v in found.items()]


def decision_for_study(study: Study, plan: dict | None, ev: list, needs_confirmed: bool) -> tuple:
    """(why not, what to show at the registration): a study that comes from an exploratory study, however it was started, needs the person's
    `worth-testing` on that exploratory study's latest reviewed preliminary result. Told to the agent, it is taken and shown as that: it starts the
    plan, and the registration that follows is the person's own act; it never stands in for that registration. One an older log holds as a comment
    or a merged pull request is taken the same way. A decision typed at a command line (practice) is taken only where
    `needs_confirmed` is false (a practice registration), and is marked."""
    problems, lines = [], []
    links = explorations_of(study, plan, ev)
    if not links:
        return problems, lines
    ex = explore_tool()
    by_data = [x for x in links if x["how"] == "the study binds working data that it explored"]
    named = [x for x in links if x not in by_data]  # the hand-over, or the proposal: each of these needs the person's word
    held_back = []
    for link in links:
        x = ex.Exploration(Path(link["dir"]))
        try:
            xev = x.events()
        except Refused as r:
            problems.append(f"the exploratory study {Path(link['dir']).name} ({link['how']}) has a log that cannot be read: {r}")
            continue
        said = ex.decision_now(xev)
        st = ex.decision_standing(xev, said) if said else None
        words = ex.decision_in_words(xev, said)
        lines.append(f"{Path(link['dir']).name} ({link['how']}): {words}")
        name = Path(link["dir"]).name
        if said is None:
            problems.append(f"this study comes from the exploratory study {name} ({link['how']}), and no person has said its latest reviewed "
                            "preliminary result is worth testing")
        elif said["data"]["answer"] != "worth-testing":
            problems.append(f"this study comes from the exploratory study {name} ({link['how']}), and the person's answer to \"is it worth testing?\" "
                            f"on its latest reviewed preliminary result is {words} (the decision `{said['data']['answer']}`), not `worth-testing`: "
                            "a preliminary result nobody called worth testing is not tested")
        elif st == PRACTICE and needs_confirmed:
            problems.append(f"this study comes from the exploratory study {name} ({link['how']}), and its answer to \"is it worth testing?\" was "
                            "typed at a command line (practice): held-out data on a real registration is unblinded only on a person's answer the "
                            "platform confirms")
        else:
            continue
        if link in by_data:
            held_back.append(problems.pop())
    if named or len(held_back) < len(by_data):
        held_back = []  # named exploratory studies each need the person's word; for data alone one exploratory study's is enough. Every one is shown
    return problems + held_back, lines


def refuse_unbound(factory, what: str) -> None:
    """Refuse `what` when anything under the factory or the tools is bound by nothing: bytecode (Python would load it in
    place of the source the checksum binds), a file in tools/ that is not a tool, a symlink."""
    planted = definition_tool().unbound_files(Path(factory or FACTORY), TOOL.parent)
    if planted:
        raise Refused(f"{what} is refused: " + "; ".join(planted[:5]) + (f"; and {len(planted) - 5} more" if len(planted) > 5 else "")
                      + ". The tools and the factory are source, bound by checksum; remove what is listed (it is no part of the "
                      "factory: Python made it, or somebody put it there) and run again. Nothing was recorded")


def registration_evidence(study: Study, a) -> dict:
    """Everything the registration checks and everything it shows, without recording anything: the tests and dry runs
    passed on exactly this plan and code, every rule met its criteria, and what the people registering are shown, as
    lines. The same for a registration typed at a command line and for a request that goes into a pull request."""
    refuse_unbound(getattr(a, "factory", None), "the registration")
    unrecorded = definition_tool().acts_change_problems(Path(getattr(a, "factory", None) or FACTORY))
    if unrecorded:
        raise Refused("the registration is refused: the factory's acts by people are not a recorded change: " + "; ".join(unrecorded)
                      + ". Nothing was recorded")
    plan = checked_plan(study)
    gone = retracted_now(study, plan)  # factory version 0.53.0: asked again at the registration, and nothing written
    if gone:
        raise Refused("the registration is refused: " + "; ".join(gone) + ". Nothing was recorded")
    ev = study.events()
    note_held_out(study, plan, ev)
    refuse_unrecorded_criteria(plan, ev, "Nothing was recorded", study)
    wanting, decisions_of = decision_for_study(study, plan, ev, needs_confirmed=False)
    if wanting:
        raise Refused("the registration is refused: " + "; ".join(wanting) + ". Nothing was recorded")
    sandboxed = release_step_problems(study, plan, ev)
    if sandboxed:
        raise Refused("the registration cannot bind the release: " + "; ".join(sandboxed[:4]) + ". Nothing was recorded")
    lines = []
    say = lines.append
    code, psha = study.code_hashes(plan), study.plan_sha()
    if None in code.values():
        raise Refused("a file the plan names is missing: " + ", ".join(k for k, v in code.items() if v is None))
    bound, ran = {}, []
    for t in FREE_TESTS:
        e = study.last("test.run", test=t)
        ran.append(e)
        if not e or e["data"]["exit"] != 0:
            raise Refused(f"{TEST_NAMES[t]}: not passed yet")
        if e["data"]["plan_sha"] != psha or e["data"]["code"] != code:
            raise Refused(f"{TEST_NAMES[t]} passed on a different plan or different code; run again")
        if e["data"]["output_record_sha"] != sha_file(study.path(plan["tests"][t]["output_record"])):
            raise Refused(f"the {t} output record on disk is not the one the study log recorded")
        bound[t] = e["data"]["output_record_sha"]
    for reh in plan.get("dry_runs") or []:
        e = study.last("dry-run.run", id=reh["id"])
        if not e or e["data"]["exit"] != 0:
            raise Refused(f"dry run `{reh['id']}` has not passed ({reh.get('why', 'it is in the plan')})")
        if e["data"]["plan_sha"] != psha or e["data"]["code"] != code:
            raise Refused(f"dry run `{reh['id']}` passed on a different plan or different code; run it again")
        bound[f"dry-run:{reh['id']}"] = e["data"]["output_record_sha"]
        ran.append(e)
    figures = figures_for_the_registration(study, plan, ev, ran)
    try:
        known = json.loads(study.path(plan["tests"]["simulation-study"]["output_record"]).read_text())
        working = json.loads(study.path(plan["tests"]["working-data"]["output_record"]).read_text())
    except ValueError:
        raise Refused("a test output record is not JSON")
    missing = unresolved(plan, working)
    if missing:
        raise Refused("the working-data output record does not carry these rule fields as numbers, so the unblinding "
                      "could not be judged: " + ", ".join(missing))
    shown = []  # what the people registering are shown: each rule or estimate, each criterion, and the rate measured beside it
    for r in items_of(plan):
        pe, (echo, as_planned) = evidence_of(r), tested_of(r)
        what = "estimate" if is_estimate(plan) else "rule"
        try:
            block = dig(known, pe["path"])
        except (KeyError, TypeError):
            raise Refused(f"{what} {r['id']}: no simulation evidence at `{pe['path']}` in the simulation study's output record")
        if not isinstance(block, dict) or block.get(echo) != as_planned:
            raise Refused(f"{what} {r['id']}: the simulation evidence is not for the {what} as planned (the output record must echo, as "
                          f"`{echo}`, the " + ("estimate and interval" if is_estimate(plan) else "supported_if and refuted_if") + " it exercised)")
        if not holds(pe["require"], block):
            raise Refused(cannot_decide(plan, r, pe, block, study))
        if is_estimate(plan):
            shown.append(f"  {r['id']} ({r.get('role', 'secondary')}): reports {r['estimate']} with its {level_words(r)} interval, "
                         f"{r['interval']['low']} to {r['interval']['high']}; an estimate registered in advance, with no verdict")
        else:
            shown.append(f"  {r['id']} ({r.get('role', 'secondary')}): supported if {conds_text(r['supported_if'])}; refuted if "
                         + ", or ".join(conds_text(g) for g in r["refuted_if"]) + "; anything else is inconclusive")
        changed = {(c["item"], c["field"]): (e, c) for e, c in criteria_changes(ev)}
        for c in pe["require"]:
            need = (" (required of every estimate)" if c["field"] in ESTIMATE_CRITERIA else "") if is_estimate(plan) else (
                " (required of every rule)" if c["field"] in REQUIRED_CRITERIA else "")
            usual = usual_for(plan, study).get(c["field"])
            was = changed.get((r["id"], c["field"]))
            shown.append(f"    {common.rate_in_words(c['field'], block.get(c['field']), c['op'], c['value'])}, measured by the simulation study"
                         + (f"; {usual_label_of(study, c['field'])} {float(usual[1]):.2f}" if usual else "")
                         + (f"; CHANGED after the simulation study first ran, from {was[1]['was']}" + (f"; now {was[1]['now']}" if was[1].get('cases') else "") + f", on {was[0]['at'][:10]} by "
                            f"{was[0]['actor']}" + (f" (asked by {was[0]['data']['told_by']})" if was[0]['data'].get('told_by') else "")
                            + f": {was[0]['data']['reason']}" if was else "") + need)
        for w in pe.get("waived") or []:
            shown.append(f"    WAIVED {w['criterion']}: {w['reason']}")
    rivals = rivals_table(plan, known)  # factory version 0.60.0: a plan with ranged rivals has the simulation study's table, for its rivals
    if ranged_rivals(plan) and not rivals["reported"]:
        raise Refused("the plan's rivals predict ranges, and " + NO_TABLE)
    if rivals["problems"]:
        raise Refused("the simulation study's table of rivals is not for the plan's rivals as they stand: " + "; ".join(rivals["problems"][:4])
                      + ". A table that is not the plan's would mislead the people registering; run the simulation study again on the plan as it is")
    design_cases = refuse_missing_cases(plan, known, study)  # factory version 0.61.0: a case the design needs, named in `computed_over`
    forecast = forecast_at_registration(study, plan)  # factory version 0.62.0: a hindcast refused; the forecast file, its date and the day of issue
    request = request_of(ev)
    if request:
        on_disk = sha_file(study.d / request["file"])
        if on_disk is None:
            raise Refused(f"the request the study was started with ({request['file']}) is missing; the registration binds it with the plan")
        request = {"file": request["file"], "sha": on_disk, "changed_since_the_start": on_disk != request["sha"]}
    definition = definition_stamp(Path(getattr(a, "factory", None) or FACTORY))
    after_unblinding = any(e["kind"] == "unblinding.started" for e in ev)
    say("What this registration binds.")
    say(f"the analysis plan: sha256 {psha}" + (" (a system trial: its held-out data is made at its own unblinding, and it can "
                                                  "close only as a system trial, never as a finding)" if is_system_trial(plan) else ""))
    started = next((e for e in ev if e["kind"] == "study.started"), None)
    if started and " ".join(str(started["data"].get("question")).split()) != " ".join(str(plan["question"]).split()):
        say("the question, as the study was started: " + str(started["data"].get("question")))
        say("the question, as the plan has it:       " + " ".join(str(plan["question"]).split()))
    if request:
        say(f"the request: {request['file']}, sha256 {request['sha']}"
              + (" (CHANGED since the study started; this is the text that is bound)" if request["changed_since_the_start"] else ""))
    else:
        say("the request: none was given when the study started, so none is bound")
    say(f"the factory: {definition['path']}, version {definition['version']}, {definition['files']} files, sha256 {definition['sha256']}")
    say(f"the tools it runs with: tools/, {definition['tools']['files']} files, sha256 {definition['tools']['sha256']}")
    say("the models its agents declare (declared, not proven): "
          + "; ".join(f"{a} {m['model']} under {m['harness']}" for a, m in sorted(definition["models"].items())))
    say("the skills its agents use, each by sha256: " + "; ".join(f"{s} {h[:16]}" for s, h in sorted(definition["skills"].items())))
    recorded = models_recorded(ev)
    say("the models this study's log records so far: "
          + ("; ".join(f"{a} {', '.join(m)}" for a, m in sorted(recorded.items())) or "no agent has written to it"))
    for remark in models_report(ev, definition)["remarks"]:
        say(f"  {remark}")
    for remark in definition["remarks"]:
        say(f"  {remark}")
    say(f"bound files ({len(code)}), each by sha256; a change to any of them, or anything new that Python could import "
          "beside them, blocks the unblinding:")
    for k in sorted(code):
        say(f"  {code[k][:16]}  {k}")
    say("commands, each with the script it runs, which is bound above:")
    for where, argv in Study.commands(plan):
        launcher, script = launch(argv)
        say(f"  {where}: {launcher} runs {script} (sha256 {code[script][:16]})")
    for reh in plan.get("dry_runs") or []:
        for n in reh.get("needs") or []:
            say(f"  dry_runs[{reh['id']}].needs: {n} (sha256 {code[str(n)][:16]})")
    environments = study.uv_environments() if uses_uv(plan) else {}
    for key, sha in environments.items():
        say(f"  a virtual environment folder that `uv run` would use: {key} (its pyvenv.cfg and interpreter, sha256 {sha[:16]}; "
              "what else is inside it is not bound)")
    asked = {w: s.get("passes_environment") for w, s in [(f"tests.{k}", v) for k, v in plan["tests"].items()]
             + [(f"dry_runs[{r['id']}]", r) for r in plan.get("dry_runs") or []] if s.get("passes_environment")}
    say("environment a command is given: a short list the tool keeps, every UV_ variable"
          + ("".join(f"; {w} is also given {', '.join(v)}" for w, v in asked.items()) if asked else "; no step asks for more"))
    say("decision rules, each criterion with the rate the simulation study measured beside it:")
    for line in shown:
        say(line)
    drew = next((e for e in ev if e["kind"] == "seed.drawn"), None)
    if any("{seed}" in str(w) for w in plan["tests"]["simulation-study"]["command"]):
        if drew["data"].get("given"):
            say(f"WARNING: the simulation study ran with seed {drew['data']['seed']}, GIVEN by whoever ran them (SF_GIVEN_SEED), not "
                f"drawn by the tool (log event {drew['seq']}): a chosen seed could have been picked for its rates. Fine for a worked "
                "example; for a study, have the tool draw it")
        else:
            say(f"the simulation study ran with seed {drew['data']['seed']}, drawn by the tool once, at their first run (log event {drew['seq']}), "
                "and given to every run; a re-run on the same code, plan and seed gives the same rates, or the run fails")
    else:
        say("the simulation study' command passes no seed: the plan check found no randomness in their Python files, and a re-run "
            "on the same code and plan gives the same rates, or the run fails")
    for word, line, why in unseeded_on_purpose(study, plan):
        say(f"  {word}, line {line}, draws randomness without the seed, on purpose: {why}")
    fixed = criteria_fixed_event(ev)
    if fixed:
        force = criteria_in_force(ev)
        say(f"the criteria were fixed when the simulation study first ran (log event {fixed['seq']}, {fixed['at'][:10]}), before the "
            f"simulation; {len(criteria_changes(ev))} recorded change(s) since")
        if force.get("kind") != plan.get("study_kind", "confirmatory") and is_estimate(plan):
            say(f"the plan became an estimate registered in advance after the simulation study first ran (it was {force.get('kind')} "
                "then); an estimate gives no verdict, and its criteria are the factory's usual ones or recorded changes")
    say("unblindings allowed: " + ", ".join(f"{t} {study.allowed(plan, t)}" for t in HELD_OUT_TESTS if t in plan["tests"]))
    history = held_out_history(study, ev, plan)
    fresh = held_out_data_of(study, plan)
    release = release_of(ev)
    wrong = release_registration_problems(study, plan, release)
    if wrong:
        raise Refused("the registration cannot bind the release: " + "; ".join(wrong))
    if release:
        n, first, last = periods_needed(release, window_for(plan, plan["tests"]["held-out"]))
        release = {**release, "needs": {"periods": n, "from": first.isoformat(), "until": last.isoformat()}}
        say(f"the release: {release_in_words(release)}; taken from {release['from']}; the plan needs "
            + (f"{n} {release['cadence']} period(s), " if n else "") + f"{first} to {last}")
    if fresh:
        say(f"the held-out data: proposed in {fresh['file']} (sha256 {fresh['sha256'][:16]}), {fresh['proposal']['kind_in_words']}, by "
            f"{fresh['proposal']['proposed']['by']}; on the record beside the studies, {fresh['record']['for_this_subject']} proposal(s) for this subject"
            + (f"; the members of the random hold-out are to be drawn at the unblinding, {fresh['proposal']['rule'].get('k')} of "
               f"{len((fresh['proposal'].get('draw') or {}).get('drawn_from') or [])}, from "
               + ("a random value the local registration makes on this machine, outside the agent's sandbox, kept in the acts ledger (a second "
                  "local registration of this study makes none), " if local_declared(getattr(a, "factory", None)) else
                  "the merge commit GitHub creates for this registration request ")
               + "and the proposal's checksum: nobody can choose them" if fresh.get("to_be_drawn_at_the_registration") else ""))
    else:
        say("the held-out data: the plan names no proposal (`data.held_out.held_out_data`), so nothing records who chose it or why")
    say("what is held out, and every change to it this study's log knows:")
    for line in held_out_in_words(held_out_block(plan)["block"]):
        say("  now: " + line[2:])
    for h in history:
        say(f"  {h['what']}" + (f" at event {h['at_event']}" if h["at_event"] is not None else "") + (f" by {h['by']}" if h.get("by") else "")
            + (f": {h['reason']}" if h.get("reason") else "") + f" (sha256 {h['sha'][:16]})")
    if not history:
        say("  no test or dry run has recorded it yet")
    on_record = record_lines(study)
    spec = plan["tests"]["held-out"]
    key, window = subject_key(plan, spec), window_for(plan, spec)
    same = [ln for ln in on_record if ln.get("key") == key and windows_overlap(ln.get("window"), window)]
    say(f"unblindings already on record beside this study: {len(on_record)}, of which {len(same)} are of this subject and an "
        "overlapping window" + ("" if not on_record else " (read them: the record matches subjects by text, a person "
                                                       "matches them by meaning)"))
    for ln in same + [ln for ln in on_record if ln not in same][-20:]:
        say(("  SAME SUBJECT  " if ln in same else "  ") + json.dumps(ln, sort_keys=True))
    if forecast:
        say(f"the forecast, issued on the day this plan is registered: {forecast['file']} (bound above with the code), scored on or after "
            f"{forecast['scoring_date']}")
    data = {"plan_sha": psha, "code": code, "output-records": bound, "after_unblinding": after_unblinding, "request": request,
            "uv_environments": environments,
            "definition": {k: definition[k] for k in ("path", "sha256", "files", "version", "models", "skills", "knowledge", "tools")},
            "models_recorded": recorded, "held_out": held_out_block(plan), "held_out_history": history,
            "held_out_data": {k: fresh[k] for k in ("file", "sha256", "kind", "seed_sha256", "revealed_seed", "to_be_drawn_at_the_registration")} if fresh else None,
            "figures": {f["file"]: f["sha256"] for f in figures}, **({"release": release} if release else {}),
            # every setting that touches the science, frozen into the record with the layer that set it (factory version 0.52.0)
            "settings": science_settings(study, getattr(a, "factory", None)),
            # the study's design, frozen with the plan (factory version 0.61.0): the result page reads it from here
            "design": design_record(study, plan, getattr(a, "factory", None)),
            **({"forecast": forecast} if forecast else {})}
    for line in decisions_of:
        say(f"the exploratory study this study comes from, and its person's decision, asked now: {line}")
    data["decisions_of"] = decisions_of
    return {"plan": plan, "ev": ev, "lines": lines, "data": data, "shown": shown, "fresh": fresh, "figures": figures, "rivals": rivals,
            "design_cases": design_cases, "forecast": forecast}


def cannot_decide(plan: dict, r: dict, pe: dict, block: dict, study=None) -> str:
    """The refusal when the simulation study show a rule cannot decide (or an estimate's interval is not one to report), in plain
    words: what was measured beside what the plan needs and the factory's usual value, and the ways on. It never offers to move a
    criterion: the criteria were fixed before the simulation ran."""
    usual = usual_for(plan, study)
    missed = [c for c in pe["require"] if not holds([c], block)]
    said = "; ".join(common.rate_in_words(c["field"], block.get(c["field"]), c["op"], c["value"])
                     + (f", the usual value {float(usual[c['field']][1]):.2f}" if c["field"] in usual and float(usual[c["field"]][1]) != float(c["value"])
                        else "") for c in missed)
    fixed = "The criteria were fixed before the simulation ran, and they are not moved to what it measured."
    if is_estimate(plan):
        return (f"estimate {r['id']}: the simulation study shows that its interval is not one to report: {said}. {fixed} Three ways on: "
                "a method whose interval covers the value put in, as a new plan tested again on the same criteria; wait for more data; "
                "or stop (`sf.py close --outcome withdrawn`). Nothing was written")
    return (f"rule {r['id']}: the simulation study shows that this rule cannot decide on this data: {said}. {fixed} Three ways on: "
            "register an estimate instead (`study_kind: estimate`: the estimate and its interval, registered in advance and reported "
            "with no verdict); wait for more data (a larger or longer hold-out, then the simulation study again on the same criteria); "
            "or stop (`sf.py close --outcome withdrawn`). Nothing was written")


def criteria_alert(ev: list) -> str:
    """The paragraph at the top of a request when a criterion was changed after the simulation study first ran: the usual value,
    the changed one, when and why. Empty when nothing was changed."""
    changes = criteria_changes(ev)
    if not changes:
        return ""
    e, c = next(((e, c) for e, c in reversed(changes) if c.get("cases")), changes[-1])  # a change of cases first: it is the one easy to miss
    more = len(changes) - 1
    name = common.rate_name(c["field"])
    if c.get("cases"):
        return "**Changed after the simulation study first ran.** " + cases_change_sentence(c) + (
            f" Changed on {e['at'][:10]} because {words_of(e['data']['reason'], 16).rstrip('.')}." + (f" And {more} more, in the details." if more else ""))
    return (f"**Changed after the simulation study first ran.** The {name} criterion of "
            f"{c['item']}: the usual value is {c['usual'].replace('>= ', 'at least ').replace('<= ', 'at most ')}, this plan's is "
            f"{c['now'].replace('>= ', 'at least ').replace('<= ', 'at most ')}, changed on {e['at'][:10]} because "
            f"{words_of(e['data']['reason'], 16).rstrip('.')}." + (f" And {more} more, in the details." if more else ""))


RUN_WORDS = {"simulation-study": "the simulation study", "working-data": "the run on the working data"}  # an output record, in words


def frozen_in_words(frozen: dict | None) -> list:
    """The science settings a registration freezes, one line each in words, with whose value it is, for the person who approves it."""
    if not frozen or not frozen.get("values"):
        return ["None: this registration freezes no setting."]
    st = settings_tool()

    def line(k, v):
        whose = st.LAYER_WORDS.get((frozen.get("layers") or {}).get(k), str((frozen.get("layers") or {}).get(k)))
        if k in st.KEYS and k.startswith("criteria."):
            return f"- {common.rate_name(k.split('.', 1)[1])}, {st.KEYS[k]['floor'][0]} {st.shown(v)}: {whose} (`{k}`)"
        return f"- the method's setting {k.split('.', 1)[1]}, {st.shown(v)}: {whose} (`{k}`)"
    return ([line(k, v) for k, v in sorted(frozen["values"].items())]
            + ["", "Registering fixes these values for this study: a later change in any layer of the settings does not move it "
               "(`sf.py settings --study ... --why KEY` shows each)."])


def registration_summary(study: Study, got: dict, factory: Path) -> list:
    """The evidence summary of a registration request, in plain words: what a person reads before approving the pull
    request. Generated from the study as it stands; the manifest beside it holds the checksums."""
    plan, ev, d = got["plan"], got["ev"], got["data"]
    started = next((e for e in ev if e["kind"] == "study.started"), None)
    runs = [e for e in ev if e["kind"] in ("test.run", "dry-run.run")]
    notes = stage_of(study, factory)["open_notes"]
    came = from_the_request(study, ev)
    reviews = [e for e in ev if e["kind"] == "review.verdict"]
    out = [f"# Request to register the plan: {plan['study']}", "",
           "This is a request to register a study's plan and code together (the factory's registration), so that its held-out data can be "
           "unblinded once. Nothing is registered by this file. Registering is a person's act: "
           + ("`uv run tools/sf.py register`, run on this machine in a terminal of their own, which checks that the checksums in "
              "`manifest.json` beside this file still match the files. Read what follows before you approve." if local_declared(factory) else
              "approving and merging the pull request that carries this folder, on the protected branch. Read what follows before you "
              "approve; the checksums are in `manifest.json` beside this file, and the required check on the pull request says whether "
              "they still match the files."), "",
           "## The question", "", str(plan["question"]).strip(), ""]
    if started and " ".join(str(started["data"].get("question")).split()) != " ".join(str(plan["question"]).split()):
        out += ["As the study was started, the question read: " + str(started["data"].get("question")), ""]
    fit = next((e for e in reversed(ev) if e["kind"] == "fit.noted"), None)
    out += ["## How well the question suits agents (the fit note from intake)", ""]
    out += fit_in_words(fit) if fit else ([f"From the exploratory study: {came['fit']}"] if came.get("fit") else fit_in_words(None))
    out += ["", "## What is published", ""] + (published_in_words(plan, study) if plan.get("published") else [
        "The plan cites no published work (`published`), and nothing says whether any was searched for. Ask what is known before you approve."])
    out += ["", "## The rivals the plan names", ""] + rivals_in_words(plan, got.get("rivals"), study)
    designed = design_in_words(plan, got.get("design_cases"), study) + forecast_in_words(got, study)  # 0.61.0: no section for a plan of no design
    out += (["", "## The study's design", ""] + designed) if designed else []
    out += ["", "## What would count for and against (the plan's rules)", ""] + ["    " + ln for ln in got["shown"]] + [""]
    out += ["## The settings that touch the science, frozen at the registration", ""] + frozen_in_words(d.get("settings")) + [""]
    out += ["## The held-out data that will check the idea, and why it was chosen", ""]
    rel = d.get("release")
    if rel:
        need = rel["needs"]
        out += [f"**The release, and the data as it stood.** The {release_in_words(rel)}. Taken from {rel['from']}, not typed. The plan needs "
                + (f"{need['periods']} {rel['cadence']} period(s), " if need["periods"] else "") + f"{need['from']} to {need['until']}. The registration "
                "binds these: the unblinding refuses held-out data with any date on or before the cut-off, and working data that has changed "
                "since the registration, and until the release can be out it says it is waiting.", ""]
    fresh = got.get("fresh")
    if fresh:
        out += held_out_tool().in_words(fresh["proposal"], record=fresh["record"]) + [""]
        out += [f"The proposal is `{fresh['file']}`; approving this registration approves that choice.", ""]
    elif is_system_trial(plan):
        out += ["This is a system trial: its held-out data is a blind test case that the tool makes and seals at the unblinding, so nobody "
                "chose it and there is nothing to propose.", ""]
    else:
        out += ["The plan names no proposal of the held-out data (`data.held_out.held_out_data`). What it holds out was written into the plan "
                "by hand, and nothing in the study records who chose it, why, or what would make it unfair. Ask before you approve. "
                "`tools/held_out.py propose` writes such a proposal from metadata only.", ""]
    why = ((plan.get("data") or {}).get("held_out") or {}).get("why_this_window")
    out += ["What the plan holds out:", ""] + held_out_in_words(d["held_out"]["block"])
    out += ([f"- Why this, as the plan says: {' '.join(str(why).split())}"] if why else []) + ["", "Every change to it this study's log knows:", ""]
    out += [f"- {h['what']}" + (f", at log event {h['at_event']}" if h["at_event"] is not None else "") + (f", by {h['by']}" if h.get("by") else "")
            + (f": {h['reason']}" if h.get("reason") else "") for h in d["held_out_history"]] or ["- nothing recorded yet"]
    out += ["", "## The simulation study, the working data and the dry runs", "",
            f"{len(runs)} attempts are in the log, of which {sum(1 for e in runs if e['data']['exit'] != 0)} failed. The output records this "
            "registration would bind (their checksums are in the manifest):", ""]
    out += [f"- {RUN_WORDS.get(name, name.replace('dry-run:', 'dry run '))}" for name in sorted(d["output-records"])]
    wv = working_values(study, plan) if headline_of(plan) else None
    if wv:
        out += ["", f"The plan's analysis on the data already seen (its working-data test) gives {headline_words(wv)}: the plan's quantity "
                "on the working data, which may be another quantity than the preliminary result."]
    out += ["", "## The figures: look at each one yourself", ""] + figures_in_words(got["figures"])
    sandboxed = sorted({(e["data"].get("ran_in") or {}).get("confined") or "not recorded" for e in runs})
    out += ["", "How the plan's commands ran (the kernel sandbox, or a scratch folder only): " + ", ".join(sandboxed) + ".", "",
            "## The code this registration would bind", "", f"{len(d['code'])} files (their checksums are in the manifest):", ""]
    out += [f"- `{k}`" + ("" if v else " MISSING") for k, v in sorted(d["code"].items())]
    out += ["", "## The factory that made this study", "",
            f"Factory version {d['definition']['version']}, {d['definition']['files']} files; the tools, {d['definition']['tools']['files']} "
            "files (both by checksum in the manifest). If the factory or the tools change after the registration, the unblinding is "
            "refused until the plan is registered again.", "",
            "The held-out data is unblinded only on a registration " + ("this machine's record of approvals holds." if local_declared(factory)
                                                                         else "the platform confirms when asked at the unblinding."), "",
            "Models its agents declare (declared, not proven): " + "; ".join(f"{k} {m['model']} under {m['harness']}" for k, m in sorted(d["definition"]["models"].items())) + ".",
            "Models the log records so far: " + ("; ".join(f"{k} {', '.join(m)}" for k, m in sorted(d["models_recorded"].items())) or "no agent has written to it") + ".", "",
            "The knowledge base (this repository's own, read in place; its checksum is recorded): " + ("; ".join(f"{b['name']} ({b['source']})"
                                                                        for b in d["definition"].get("knowledge") or []) or "none declared") + ".", "",
            "## Open notes", ""] + ([f"- {n}" for n in notes] or ["None."])
    out += ["", "## The exploratory study that led here, and what its reviewer said", ""]
    for line in d.get("decisions_of") or []:
        out += [f"**The exploratory study, and the answer to \"is it worth testing?\", asked now.** {line}", ""]
    if came["how_it_was_found"] or came["review_of_the_preliminary_result"]:
        out += ["How many things were tried: " + str(came["how_it_was_found"] or "the request does not say."), "",
                "The review of the preliminary result: " + str(came["review_of_the_preliminary_result"] or "the request does not say."), "",
                "A person's answer on the preliminary result (is it worth testing?): " + str(came["decision"] or "the request does not say; ask before you approve."), ""]
    elif d.get("decisions_of"):
        out += ["This study's request carries no hand-over from that exploratory study: read its log for how many things were tried before it.", ""]
    else:
        out += ["This study's request carries no hand-over from an exploratory study, and no exploratory study in the workspace held out its proposal "
                "or explored the data it binds, so nothing is known here about what was tried before it.", ""]
    out += ["Reviews recorded in this study's own log so far: " + ("; ".join(f"{e['actor']} {e['data']['verdict']}" for e in reviews) or "none (a study is reviewed after its unblinding)") + ".", "",
            "## The record: everything the registration binds, with checksums", "", "```"] + got["lines"] + ["```"]
    return out


def asked_of(a) -> list:
    """The questions the agent asked the person early and their answers (`--asked QUESTION=ANSWER`), or a refusal."""
    asked, problem = common.parse_asked(getattr(a, "asked", None))
    if problem:
        raise Refused(problem)
    return asked


def recommendation_of(a) -> tuple:
    """(recommend, why, asked): the agent's recommendation, refused when there is none, and what it recorded from the person."""
    problem = common.recommendation_problem(getattr(a, "recommend", None), getattr(a, "why", None))
    if problem:
        raise Refused(problem + ". Nothing was written")
    return a.recommend, " ".join(str(a.why).split()), asked_of(a)


def readable_top(lines: list, why: str | None = None) -> list:
    """The request's lines, refused when its summary would not read at a glance (common.top_problems): the agent's
    `--why` is the part it controls, so the refusal says how many words it takes and how many it may take here."""
    problems = common.top_problems("\n".join(lines))
    if problems:
        total, mine = common.counted_words(common.summary_part("\n".join(lines))), common.counted_words(why)
        room = common.SUMMARY_PART_WORDS - (total - mine)
        if why is not None and total > common.SUMMARY_PART_WORDS:
            problems[0] += (f"; `--why` takes {mine} of them: say it in {room} or fewer" if room >= 3 else
                            f"; `--why` takes {mine} of them, and the rest already takes {total - mine}: a tool's words are too long here, "
                            "which is a fault to raise")
        raise Refused("the top of the request would not read at a glance: " + "; ".join(problems)
                      + ". Say `--why` in fewer words; the full reasoning belongs in the record. Nothing was written")
    return lines


def words_of(text, n: int) -> str:
    """At most n words of `text`, on one line, ending in a full stop."""
    w = " ".join(str(text or "").split()).split(" ")
    t = " ".join(w[:n]).rstrip(".,;:") + ("..." if len(w) > n else "")
    return t if t.endswith((".", "?", "!", "...")) else t + "."


def rule_in_words(plan: dict) -> str:
    """The plan's primary rule, in a line: what would count for the idea; or, for an estimate, what is reported."""
    rules = items_of(plan)
    r = next((x for x in rules if x.get("role") == "primary"), rules[0] if rules else None)
    if not r:
        return "the plan has no rule"
    if is_estimate(plan):
        return (f"the estimate {r['id']} registered in advance: {r['estimate']} with its {level_words(r)} interval, {r['interval']['low']} "
                f"to {r['interval']['high']}, reported with no verdict")
    return f"the rule {r['id']}: supported if {conds_text(r['supported_if'])}, refuted if " + ", or ".join(conds_text(g) for g in r["refuted_if"])


def registration_top(study: Study, got: dict, recommend: str, why: str, asked: list, local: bool = False) -> list:
    """The layered top of a registration request (common.layered_summary): what a person reads first, wherever they read it."""
    plan, d, ev = got["plan"], got["data"], got["ev"]
    runs = [e for e in ev if e["kind"] in ("test.run", "dry-run.run")]
    came = from_the_request(study, ev)
    rel, fresh = d.get("release"), got.get("fresh")
    what = (f"the release after {rel['cut_off']}" if rel else words_of(fresh["proposal"].get("kind_in_words"), 6).rstrip(".")
            if fresh else "a blind test case the tool makes" if is_system_trial(plan) else "the data the plan holds out")
    reviewed = came.get("review_of_the_preliminary_result") or ""
    return common.layered_summary(local="registration" if local else False,
        title=f"Request to register the plan: {plan['study']}",
        estimate_so_far=preliminary_result_headline(came) or working_headline(study, plan, came),  # above the summary (0.60.0: the 150 words)
        deciding=(f"Whether to register the plan of {plan['study']}"
                  + (f", an estimate of {estimate_of(plan)[0].lower() + estimate_of(plan)[1:]}. " if is_estimate(plan) and estimate_of(plan) else
                     f": {words_of(plan['question'], 10 if headline_of(plan) else 12)} ")
                  + ("Registered, its held-out data is unblinded once" + (": an estimate registered in advance, no verdict." if is_estimate(plan) else ".")
                     if headline_of(plan) else
                     f"Registered, its held-out data ({what}) is unblinded once, "
                     + ("and the estimate registered in advance is reported with its interval, with no verdict." if is_estimate(plan) else
                        "judged by fixed rules."))),
        alert=" ".join(x for x in (criteria_alert(ev), own_claim_alert(ev)) if x), model_knows=plan.get("model_may_already_know") or "",
        recommend=recommend, why=why,
        leads_to={"merge": ("Registered here, in a record the agent cannot write; " if local else "Registered; ")
                           + "the held-out data is unblinded when available; you are told the "
                           + ("estimate and its interval." if is_estimate(plan) else "result."),
                  "change": "Nothing is registered; the agent changes the plan and asks again.",
                  "close": "Nothing is registered; the held-out data stays unopened."},
        wrong="A weak plan registered uses up the held-out data; holding back a sound one costs only time.",
        asked=list(asked) + came["told"], figures=[{"file": f["file"], "caption": f["caption"]} for f in got["figures"]], up="../",
        verdict=(f"Of the preliminary result this study comes from: {reviewed}" if reviewed else
                 "No reviewer has read this plan: a study is reviewed after its unblinding, and the preliminary result it came from, if any, before it."),
        tried=(f"{len(runs)} runs of the plan's simulation study, working-data test and dry runs, {sum(1 for e in runs if e['data']['exit'] != 0)} of them failed. "
               + (f"Before it, the exploratory study: {came['how_it_was_found']}" if came.get("how_it_was_found") else "")),
        depends_on=(f"{rule_in_words(plan)[0].upper() + rule_in_words(plan)[1:]}; the held-out data, {what}; the factory, version "
                    f"{d['definition']['version']}, and its tools, which must not change before the unblinding."),
        record=[("The analysis plan", "../analysis-plan.yaml"), ("What the registration binds, by checksum", "manifest.json"),
                ("The study log", "../study-log.jsonl")] + ([("The request", f"../{d['request']['file']}")] if d.get("request") else []))


def working_values(study: Study, plan: dict) -> dict | None:
    """The plan's headline as the working-data test's output record gives it (the plan's own analysis on the data already seen)."""
    try:
        output_record = json.loads((study.d / plan["tests"]["working-data"]["output_record"]).read_text())
    except (OSError, ValueError, KeyError, TypeError):
        output_record = None
    return headline_values(plan, output_record)


def preliminary_result_headline(came: dict | None) -> str:
    """The preliminary result a study from an exploratory study comes from, as its hand-over gives it, without the analysis's id, named as that
    (factory version 0.49.1); empty when the request carries none."""
    preliminary_result = re.sub(r",? from A-\d+(?:,? (?:and )?A-\d+)*\.?$", "", str((came or {}).get("estimate") or "").strip()).rstrip(". ")
    return (f"The preliminary result this study comes from, on the data already seen: {preliminary_result}. The plan registers its own quantity, "
            "below.") if preliminary_result else ""


def working_headline(study: Study, plan: dict, came: dict | None = None) -> str:
    """The estimate so far of a registration request for a study that does not come from a preliminary result, shown above the summary: the
    working-data test's number, the plan's quantity on the data already seen; or a plain word that it gives none. A study from an
    exploratory study shows the preliminary result there instead (preliminary_result_headline; factory version 0.49.1: the working-data
    test's number is the plan's quantity on a window of the working data, often another quantity than the preliminary result; the details
    give it under its own name). Until 0.60.0 it stood inside the summary, whose 150 words it could fill with a long `headline.of`."""
    if not headline_of(plan):
        return ""
    hv = working_values(study, plan)
    return (f"On the data already seen: {headline_words(hv)}." if hv else
            "The working data's output record gives no estimate with its interval.")


def cmd_request_registration(study: Study, a) -> None:
    """Write the registration request into the study: the evidence summary a person reads and the manifest of what the
    registration would bind. An agent may do this; it records nothing as registered."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    study.check_actor(a.by)
    recommend, why, asked = recommendation_of(a)
    ask_published_retractions(study, a.by)  # factory version 0.53.0: each work the plan cites, asked again and recorded, before the request binds the library
    got = registration_evidence(study, a)
    manifest = manifest_now(study, got["plan"], got["ev"], factory, "registration")
    head = got["ev"][-1]
    manifest.update(log_head={"seq": head["seq"], "hash": head["hash"]}, prepared={"by": a.by, "at": now()},
                    protected_branch=(acts_declared(factory).get("registration") or {}).get("protected_branch"),
                    repository=(acts_declared(factory).get("registration") or {}).get("repository"),
                    after_unblinding=got["data"]["after_unblinding"])
    manifest.update(recommendation={"recommend": recommend, "why": why}, asked=[{"question": q, "answer": x} for q, x in asked])
    msha, ssha = write_request(study, "registration-request", readable_top(registration_top(study, got, recommend, why, asked, local_declared(factory)), why) + registration_summary(study, got, factory)[2:], manifest, a.by)
    study.append(a.by, "registration.requested", {"manifest_sha": msha, "summary_sha": ssha, "plan_sha": manifest["plan_sha"],
                                          "held_out_sha": manifest["held_out"]["sha"]})
    print(f"registration request written: {study.d.name}/registration-request/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). Nothing is "
          "registered. " + ("The person reads it and registers the plan on this machine" if local_declared(factory) else
                        "Commit the study, open a pull request against the protected branch, and have it approved and merged by the "
                        "people the factory names; the merge is the registration"))
    for line in request_commands(study, "registration", manifest.get("protected_branch"), getattr(a, "factory", None)):
        print(line)


def cmd_check_request(study: Study, a) -> None:
    """Does the request in the study still match the files it was made from? The pull request's required check."""
    if a.act not in ("registration", "sign-off", RETRY_ACT):
        raise Refused("`--act` is registration, sign-off or retry")
    asked, done = study.last(f"{a.act}.requested"), study.last("registration.recorded")
    after = (a.act == "registration" and done is not None and asked is not None and done["seq"] > asked["seq"]
             and route_of(done) in (LOCAL, PULL_REQUEST))  # registered on it on a real route (0.62.2); a typed one changes nothing
    problems = request_problems(study, a.act, Path(getattr(a, "factory", None) or FACTORY), skip=AFTER_REGISTRATION if after else ())
    if problems:
        raise Refused(f"the {a.act} request does not match the files as they stand: " + "; ".join(problems[:8])
                      + f". Prepare it again (`sf.py request-{a.act}`), and have it approved as it then stands")
    print(f"{a.act} request: the manifest matches the files as they stand")


def cmd_registration(study: Study, a) -> None:
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if getattr(a, "record_merge", None):
        record_merged_act(study, a, "registration", factory)
        return
    if getattr(a, "local", False):
        problems = request_problems(study, "registration", factory)
        if problems:
            raise Refused("the registration is made on the registration request as it stands, and it does not match the files: " + "; ".join(problems[:6])
                          + ". The agent writes it again (`sf.py request-registration`); nothing was recorded")
        with settings_of_the_request(study, json.loads((study.d / "registration-request" / "manifest.json").read_text())):
            got = registration_evidence(study, a)
        e = record_local_act(study, a, "registration.recorded", {**got["data"], "evidence": None,
                                                          "registration_request": {"manifest_sha": sha_file(study.d / "registration-request" / "manifest.json")}},
                             factory, local_random_value(study, got["plan"]))
        print("The plan is registered: the plan and its code are fixed on this machine. Once the study and acts/ are in a commit (the agent may "
              "make it), the held-out data can be unblinded once.")
        return
    need_person(a, "the registration")
    refuse_typed_act(a, "registration", factory)
    got = registration_evidence(study, a)
    for line in got["lines"]:
        print(line)
    print("THIS IS A PRACTICE REGISTRATION, typed at a command line: no pull request, no approval the platform recorded. The study says so "
          "in its status, on its scorecard and in its finding, and it cannot close as a signed finding")
    e = study.append(a.by, "registration.recorded", {**got["data"], "evidence": a.evidence, "route": PRACTICE})
    print("The plan is registered (practice: the registration)" + (" (AFTER an unblinding: this study is now exploratory)" if got["data"]["after_unblinding"] else ""))
    for line in common.post_this(f"{e['seq']}:{e['hash']}", "Post this log fingerprint where the workspace cannot rewrite it:"):
        print(line)


AFTER_REGISTRATION = ("library",)  # what may change after the registration, each change in the study log (the library's, through `sf.py library`)


def left_out_problems(study: Study, skip: tuple) -> list:
    """What the unblinding's check leaves out of the comparison is still held to the study log (0.62.2): the library, to its last
    `library.written`, so a library changed through the tool goes on and one changed outside it is refused."""
    if "library" not in skip:
        return []
    try:
        Library.of_study(study.d).entries()
    except Refused as r:
        return [str(r)]
    return []


def held_settings_problems(study: Study, manifest: dict, text: str, factory, skip: tuple) -> list:
    """The request's science settings, held to the layers as they stand until the registration; at the unblinding's check (`skip`) to
    the ones the registration froze (0.62.2), since a later change in any layer cannot move a registered study (docs/SETTINGS.md)."""
    frozen = ((study.last("registration.recorded") or {}).get("data") or {}).get("settings")
    carried = manifest.get("settings") if isinstance(manifest, dict) else None
    if skip and isinstance(frozen, dict) and isinstance(carried, dict) and carried == frozen:
        return carried_settings_problems(study, manifest, text, factory, layers=False)
    return carried_settings_problems(study, manifest, text, factory)


def request_problems(study: Study, act: str, factory: Path, merged: dict | None = None, skip: tuple = ()) -> list:
    """Why a request in the study no longer matches the files it was made from, in plain words; empty when it does. With
    `merged` (the manifest as the merge commit holds it, read by `merge_problems`), the files here are held to that manifest
    too, so the request in the work tree cannot stand in for the one that was merged (A7-09)."""
    folder = f"{act}-request"
    if act == RETRY_ACT:
        return retry_request_problems(study, merged)
    if merged is not None:
        try:
            text = (study.d / folder / "EVIDENCE.md").read_text()
        except OSError:
            text = ""
        carried = held_settings_problems(study, merged, text, factory, skip) + left_out_problems(study, skip)
        with settings_of_the_request(study, merged):
            here = manifest_now(study, checked_plan(study), study.events(), factory, act)
        return carried + manifest_difference({k: v for k, v in merged.items() if k in here and k not in skip},
                                             {k: v for k, v in here.items() if k not in skip})  # both sides (0.62.1)
    try:
        asked = json.loads((study.d / folder / "manifest.json").read_text())
        text = (study.d / folder / "EVIDENCE.md").read_text()
    except (OSError, ValueError):
        return [f"the study holds no readable {folder}/manifest.json and EVIDENCE.md: run `sf.py request-{act}`"]
    if asked.get("evidence_summary_sha") != sha_text(text):
        return ["the evidence summary (EVIDENCE.md) is not the one the manifest names: it was edited after the request was prepared"]
    plan = checked_plan(study)
    carried = held_settings_problems(study, asked, text, factory, skip) + left_out_problems(study, skip)
    late = forecast_request_problem(study, plan) if act == "registration" else None  # a forecast overtaken by its window (0.62.0)
    with settings_of_the_request(study, asked):
        here = manifest_now(study, plan, study.events(), factory, act)
    return ([late] if late else []) + carried + manifest_difference({k: v for k, v in asked.items() if k in here and k not in skip},
                                                                    {k: v for k, v in here.items() if k not in skip})  # both sides (0.62.1)


@contextlib.contextmanager
def settings_of_the_request(study: Study, manifest: dict | None):
    """While a registration request is checked or recorded, the science settings are those it carries (factory version 0.52.0): the
    ones people approve. The personal layer and yours are on the machine that wrote the request, not on the one that runs the check
    or records the merge, so they are carried in the request, never worked out again; the method's settings a command reads are
    bound with the code the tests ran on, so the tests show them too."""
    frozen = (manifest or {}).get("settings") if isinstance(manifest, dict) and (manifest or {}).get("act") == "registration" else None
    key = str(study.d)
    before = SETTINGS_FROM_REQUEST.get(key)
    if isinstance(frozen, dict) and isinstance(frozen.get("values"), dict):
        SETTINGS_FROM_REQUEST[key] = frozen
    try:
        yield
    finally:
        if before is None:
            SETTINGS_FROM_REQUEST.pop(key, None)
        else:
            SETTINGS_FROM_REQUEST[key] = before


def record_merged_act(study: Study, a, act: str, factory: Path) -> None:
    """Record a registration or a sign-off whose act was a pull request merged on the protected branch. Run by the job
    that follows the merge (factory/harnesses/github), under the platform's name. What is recorded is a merge found
    with git and the names in the file that job handed over; the act stands as `approved on GitHub, not checked`
    until the platform is asked (`sf.py verify-acts`), because this command cannot tell the job from anybody else
    who runs it with a file of their own."""
    if not PLATFORM_ACTOR.fullmatch(str(a.by)):
        raise Refused(f"a merged {act} is recorded under the platform's name (`--by platform:github`), by the job that follows the merge; "
                      "the people who approved are read from the platform's record, not typed")
    rules = act_rules(factory, act)
    declared = {act: rules}
    rec = platform_record(a.platform_record, act, declared)
    if rec["merge_commit"] != a.record_merge:
        raise Refused("`--record-merge` names another commit than the platform's record of the merged pull request")
    branch = rules.get("protected_branch")
    if rec["branch"] != branch:
        raise Refused(f"the pull request was merged into `{rec['branch']}`; the factory names `{branch}` as the protected branch for the {act}")
    folder = f"{act}-request"
    methods = [str(m) for m in (declared.get(act) or {}).get("merge_methods") or ["merge"]]
    problems, found = merge_problems(study, {"commit": rec["merge_commit"], "branch": branch}, folder, methods)
    if problems:
        raise Refused(f"the merge does not check out, so no {act} is recorded: " + "; ".join(problems))
    manifest = found["manifest"]
    stale = [str(r.get("login")) for r in rec["reviews"] if r.get("commit_id") and r.get("manifest_sha_at_review") not in (None, found["sha"])]
    if stale:
        raise Refused("the request changed after the approval of " + ", ".join(stale) + ": an approval covers the request as it stood "
                      "when it was given")
    differs = request_problems(study, act, factory) or request_problems(study, act, factory, merged=manifest)
    if differs:
        raise Refused(f"the files here are not the ones the merged request binds, so no {act} is recorded: " + "; ".join(differs[:8]))
    with settings_of_the_request(study, manifest):
        record_the_merge(study, a, act, factory, rec, branch, declared, found, manifest)


def record_the_merge(study: Study, a, act: str, factory: Path, rec: dict, branch, declared: dict, found: dict, manifest: dict) -> None:
    """The second half of record_merged_act, once the merge checks out: the event, with the request's science settings in force."""
    ev = study.events()
    merge = {"commit": rec["merge_commit"], "branch": branch, "ref_checked": found["ref"], "pull_request": rec["pull_request"],
             "url": rec["url"], "platform": rec["platform"], "merged_at": rec["merged_at"], "people": rec["people"],
             "manifest_sha": found["sha"], "approvals_asked": int((declared.get(act) or {}).get("approvals") or 1),
             "method": found["method"], "parents": found["parents"],
             "repository": found["manifest"].get("repository") or (declared.get(act) or {}).get("repository"),
             "people_source": "the file handed to this tool with --platform-record, on the machine where the command ran: not "
                              "checked with the platform, and no proof of who approved"}
    handed = (f"Its standing is `{MERGE_FOUND}`: git here shows the merge, and the names (" + ", ".join(rec["people"]["approved"])
              + ") are what the file handed to this tool says, which proves nothing about people. `sf.py verify-acts` asks the platform")
    if act == RETRY_ACT:
        _plan, _ev, n = retryable(study, manifest.get("test"))
        if n != manifest.get("n"):
            raise Refused(f"the merged retry request names unblinding {manifest.get('n')}, and the unblinding that can be retried is {n}")
        e = study.append(a.by, "retry.recorded", {"test": manifest["test"], "n": n, "reason": manifest.get("reason"), "evidence": rec["url"],
                                                  "route": PULL_REQUEST, "merge": merge})
        print(f"Unblinding {n} of {manifest['test']} retried: a merge found with git, {rec['merge_commit'][:12]} on `{branch}`, recorded for pull "
              f"request {rec['pull_request']}. {handed}; a new unblinding waits until it is verified")
    elif act == "registration":
        got = registration_evidence(study, a)
        e = study.append(a.by, "registration.recorded", {**got["data"], "evidence": rec["url"], "route": PULL_REQUEST, "merge": merge})
        print(f"The registration of the plan: a merge found with git, {rec['merge_commit'][:12]} on `{branch}` ({found['method']}), recorded for pull request "
              f"{rec['pull_request']}. {handed}")
    else:
        rep = check_log(study, getattr(a, "anchor", None) or manifest.get("anchors"))
        att = attached_finding(ev)
        decision = manifest.get("decision")
        if decision not in ("signed", "declined"):
            raise Refused("the merged sign-off request names no decision (signed or declined)")
        if decision == "signed" and (rep["status"] != READY or not att):
            raise Refused(f"only a study whose log check says it is ready is recorded as signed (this one is: {rep['status']})")
        e = study.append(a.by, "sign-off.recorded", {"decision": decision, "evidence": rec["url"], "route": PULL_REQUEST, "merge": merge,
                                                      "status_at_decision": rep["status"], "comment": getattr(a, "comment", None),
                                                      "finding": {"file": att["data"]["file"], "sha": att["data"]["sha"]} if att else None})
        print(f"The sign-off: {decision}, a merge found with git, {rec['merge_commit'][:12]} on `{branch}` ({found['method']}), "
              f"recorded for pull request {rec['pull_request']}. {handed}"
              + ("; until then the study is awaiting verification, not signed" if decision == "signed" else ""))
    for line in common.post_this(f"{e['seq']}:{e['hash']}", "Post this log fingerprint where the workspace cannot rewrite it:"):
        print(line)


def harness_of(name: str) -> tuple:
    """(the verifier of a harness of this factory's own definition, the `platform` block of its harness.yaml). The
    verifier is the file `verify_acts.py` in that harness's folder: it holds what is about one platform, and the one
    function that calls it. Its address is the one host the verifier itself names; a harness.yaml that names another
    is refused, so nothing in the factory or the environment can send the question elsewhere."""
    folder = FACTORY.resolve() / "harnesses" / name
    try:
        block = (yaml.safe_load((folder / "harness.yaml").read_text()) or {}).get("platform") if re.fullmatch(r"[a-z][a-z0-9-]{0,40}", name) else None
    except (OSError, yaml.YAMLError):
        block = None
    if not isinstance(block, dict) or not str(block.get("api") or "").startswith("https://") or not (folder / "verify_acts.py").is_file():
        raise Refused(f"the factory names no harness (`{name}`) that can ask a platform (a folder in harnesses/ with a "
                      "`platform.api` that begins with https:// and a verify_acts.py): the act stays at `" + MERGE_FOUND + "`")
    key = f"sf_verify_acts_{name.replace('-', '_')}"
    if key not in sys.modules:
        spec = _source_spec(key, folder / "verify_acts.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    mod = sys.modules[key]
    if block["api"].rstrip("/") != str(getattr(mod, "API", "")).rstrip("/"):
        raise Refused(f"the harness `{name}` names {block['api']} as the platform's address, and its verifier asks {getattr(mod, 'API', None)} "
                      "and nowhere else: the address is not something a factory, an option or the environment can change")
    return mod, block


def act_harness(factory: Path, act: str) -> tuple:
    """(the verifier of the harness that carries an act, the `platform` block of its harness.yaml), loaded only from this
    factory's own definition, the one beside this tool."""
    if Path(factory).resolve() != FACTORY.resolve():
        raise Refused("an act is verified with the harness of this factory's own files (factory/ beside the tools): the program "
                      "that asks the platform is not taken from another folder")
    return harness_of(str(act_rules(factory, act).get("harness") or ""))


def run_verifier(argv: list, **kw) -> subprocess.CompletedProcess:
    """The one place the program that asks the platform is started (a self-test watches it here, and starts nothing)."""
    return subprocess.run(argv, **kw)


def platform_answer(what: str, expect: dict, mod, block: dict) -> dict:
    """The platform's answer to one question (`act`: a registration, a sign-off, a retry, or a decision or an acceptance as a pull request), from the one
    function that asks it, `platform_call` in the harness's verify_acts.py, run in a process of its own: a Python that
    reads no bytecode, no user site and no start-up file, with an environment the tool builds to hold the token and this
    machine's proxy and certificate settings. The answer says how it was asked (`via`). In a self-test a stand-in in this
    process answers (PLATFORM_CALL), and its answer is marked as a stand-in's."""
    names = [n for n in mod.TOKEN_NAMES if str(os.environ.get(n) or "").strip()]
    if PLATFORM_CALL is not None:
        got = mod.verify(PLATFORM_CALL, mod.API, "a-self-test", expect)
        got.update(stand_in_for_the_platform=True, token_from=names[0] if names else None,
                   via={"host": "a stand-in for the platform, in this process"})
        return got
    out = {"result": NOT_CHECKED, "problems": [], "told": {}, "asked": [], "stand_in_for_the_platform": False, "token_from": names[0] if names else None,
           "via": {"host": getattr(mod, "HOST", None)}}
    if not names:
        out["problems"] = ["no token: the platform is asked with a token from the environment (" + ", ".join(mod.TOKEN_NAMES) + "), and none "
                           "of those is set. Nothing was asked, so nothing is verified"]
        return out
    planted = definition_tool().unbound_files(FACTORY, TOOL.parent)
    if planted:
        out["problems"] = ["the platform was not asked: there is bytecode or a file bound by nothing under factory/ or tools/ ("
                           + "; ".join(planted[:3]) + "), and the program that asks is one of those files' neighbours"]
        return out
    env = {names[0]: os.environ[names[0]]}
    for k in (*getattr(mod, "ROUTE", ()), "SYSTEMROOT", "WINDIR"):  # how a request travels from here; what a Windows process needs to open a socket
        if os.environ.get(k):
            env[k] = os.environ[k]
    try:
        done = run_verifier([sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}", str(Path(mod.__file__).resolve()), "--ask"],
                              input=json.dumps({"what": what, "expect": expect}), capture_output=True, text=True,
                              env=env, cwd=tempfile.gettempdir(), timeout=900)
        got = json.loads(done.stdout.strip().splitlines()[-1]) if done.stdout.strip() else None
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        got = None
        out["problems"] = [f"the program that asks the platform did not answer ({type(e).__name__})"]
    if not isinstance(got, dict) or got.get("result") not in (VERIFIED, REFUTED, NOT_CHECKED):
        out["problems"] = out["problems"] or ["the program that asks the platform gave no answer that can be read"]
        return out
    got.update(stand_in_for_the_platform=False, token_from=names[0])
    return got


def verify_act(study: Study, ev: list, e: dict, act: str, factory: Path) -> dict:
    """Verify one registration or sign-off that was recorded from a merge: first what git shows here, then the platform,
    asked now. Returns the data of an `act.verification` event: the result (`verified`, `refuted` or `not checked`),
    why, what the platform said, every endpoint that was asked, the name of the variable the token came from, how the
    platform was asked (`via`: the host), and whether a stand-in answered. Nothing here
    reads a file of names, or an earlier verification: the people are what the platform answers now, or they are not
    verified."""
    merge = e["data"].get("merge") or {}
    data = {"act": act, "of": {"seq": e["seq"], "hash": e["hash"], "merge_commit": merge.get("commit")}, "result": NOT_CHECKED,
            "problems": [], "told": {}, "asked": [], "stand_in_for_the_platform": PLATFORM_CALL is not None}
    problems, found = merge_problems(study, merge, f"{act}-request")
    if not problems and found["sha"] != merge.get("manifest_sha"):
        problems.append("the manifest in the merge commit is not the one the log recorded")
    head = (found or {}).get("manifest", {}).get("log_head") if found else None
    if isinstance(head, dict) and str(head.get("seq")).isdigit():
        at = int(head["seq"])
        data["log_head_at_the_request"] = {"seq": at, "hash": head.get("hash")}
        if at >= len(ev) or ev[at]["hash"] != head.get("hash"):
            problems.append(f"the study log here is not the log the merged request was made from: the request pins event {at} with a "
                            "checksum this log does not have there, so the log was rewritten before the act")
    if problems:
        data.update(result=REFUTED, problems=["git here: " + p for p in problems])
        return data
    mod, block = act_harness(factory, act)
    declared = act_rules(factory, act)
    repository = merge.get("repository") or found["manifest"].get("repository") or declared.get("repository")
    data.update(platform=block.get("name"), api=mod.API, repository=repository)
    if not repository:
        data["problems"] = ["neither the merged request nor the factory names the repository on the platform (`repository: owner/name`)"]
        return data
    expect = {"repository": repository, "branch": merge.get("branch"), "commit": merge.get("commit"), "parents": found["parents"],
              "approvals": int(merge.get("approvals_asked") or declared.get("approvals") or 1), "request": found["files"]}
    got = platform_answer("act", expect, mod, block)
    data.update({k: got.get(k) for k in ("result", "problems", "told", "asked", "answers_sha256", "via", "token_from", "stand_in_for_the_platform")})
    data["told"] = data["told"] or {}
    data["asked"] = data["asked"] or []
    data["problems"] = data["problems"] or []
    return data


def cmd_verify_acts(study: Study, a) -> None:
    """Ask the platform about this study's registration and sign-off, and record what it said. Anybody can run this, at any
    time, also on a closed study and also somebody who was not there: it needs the clone, the network and a token
    that may read the repository. Only its answer moves an act to `approved and checked`."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if not getattr(a, "report_only", False):
        study.check_actor(a.by)
    ev, out, live = study.events(), {}, {}
    for act, kind in (("registration", "registration.recorded"), ("sign-off", "sign-off.recorded"), (RETRY_ACT, "retry.recorded")):
        e = next((x for x in reversed(ev) if x["kind"] == kind), None)
        if e is None and act == RETRY_ACT:
            continue  # a retry is shown only where there is one
        if e is None:
            out[act] = {"standing": None, "said": "not made"}
        elif route_of(e) == LOCAL:
            got = local_answer(study, e, factory)
            out[act] = {"standing": got["standing"], "said": "made on this machine (local mode): the ledger was read, and no platform is asked",
                        "ledger": got["ledger"], "problems": got["problems"]}
        elif route_of(e) != PULL_REQUEST:
            out[act] = {"standing": PRACTICE, "said": "typed at a command line: there is nothing to verify, and it stays practice"}
        else:
            data = ask_now(study, ev, e, act, factory)
            if not getattr(a, "report_only", False):
                study.append(a.by, "act.verification", data)
                ev = study.events()
            live[act] = data
            st = standing_of(ev, e, data)
            out[act] = {"standing": st, "result_of_this_verification": data["result"], "problems": data["problems"],
                        "asked": [f"{q['status']} {q['endpoint']}" for q in data["asked"]], "token_from": data.get("token_from"),
                        "how_it_was_asked": via_words(data),
                        **({"A STAND-IN ANSWERED": "a stand-in for the platform in this process: its answer is no verification outside a self-test"}
                           if data.get("stand_in_for_the_platform") else {}),
                        "approved_by": [p["login"] for p in (data["told"].get("approved_by") or [])],
                        "pull_request": (data["told"].get("pull_request") or {}).get("url"), "recorded": not getattr(a, "report_only", False)}
    print(json.dumps({"study": study.d.name, "acts": out, "finding_first_line": finding_line(ev, live=live),
                      "what_verified_means": "the platform, asked now, said the commit is the merge of a pull request into the protected "
                                             "branch of the named repository, approved on the request as merged by enough accounts other "
                                             "than its author. Whether those accounts are the right people is for whoever reads the names"}, indent=1))
    short = [act for act, v in out.items() if v.get("result_of_this_verification") is not None and v.get("standing") != APPROVED_CHECKED]
    if short:
        raise Refused("not verified: " + "; ".join(f"the {act} ({out[act]['result_of_this_verification']}): " + " | ".join(out[act]["problems"][:3]) for act in short))


def cmd_show_finding(study: Study, a) -> None:
    """The finding in force, under a first line that says how the study's two acts stand now."""
    ev = study.events()
    att = attached_finding(ev)
    if not att:
        raise Refused("no finding is attached")
    rep = check_log(study)
    print(status_in_words(rep["finding_first_line"]))  # the scientist's words for the responsible scientist (0.48.1); the JSON keeps the record's
    print()
    print((study.d / att["data"]["file"]).read_text(), end="")


def judge(plan: dict, output_record_path: Path, data_path: Path, exit_code) -> tuple:
    """The registered rules, applied to an output record: (outcome per rule, why the method declined or None). An output record
    counts only when the run exited 0 and the output record names, by checksum, the data that was fetched."""
    output_record = None
    if exit_code == 0 and output_record_path.is_file():
        try:
            output_record = json.loads(output_record_path.read_text())
        except ValueError:
            output_record = None
    # an unblinding's output record must name the data it read, by hash; a command that ignored the fetch has no result
    data_sha = sha_file(data_path)
    if not (isinstance(output_record, dict) and isinstance(output_record.get("data"), dict) and data_sha is not None
            and output_record["data"].get("sha256") == data_sha):
        output_record = None
    declined = output_record.get("refused") if isinstance(output_record, dict) else None
    if isinstance(output_record, dict) and not declined and unresolved(plan, output_record):
        output_record = None  # an output record the rules cannot read is a failed run, never a quiet inconclusive
    outcomes = {}
    for r in items_of(plan):
        if not isinstance(output_record, dict):
            outcomes[r["id"]] = "run-failed"
        elif is_estimate(plan):  # an estimate registered in advance gives no verdict: it is estimated, or the method declined
            outcomes[r["id"]] = "not estimated" if declined else "estimated"
        elif declined:
            outcomes[r["id"]] = "inconclusive"  # planned: the registered method declining to estimate is a result
        elif holds(r["supported_if"], output_record):
            outcomes[r["id"]] = "supported"
        elif any(holds(g, output_record) for g in r["refuted_if"]):
            outcomes[r["id"]] = "refuted"
        else:
            outcomes[r["id"]] = "inconclusive"
    return outcomes, (str(declined)[:300] if declined else None)


def reported_estimates(plan: dict, output_record_path: Path, outcomes: dict) -> dict:
    """For a plan of kind `estimate`, what the unblinding reports of each estimate that was estimated: {id: {estimate, low, high,
    level}}, read from the output record the registered analysis wrote. Empty for a plan with rules."""
    if not is_estimate(plan):
        return {}
    try:
        output_record = json.loads(output_record_path.read_text())
    except (OSError, ValueError):
        return {}
    out = {}
    for e in items_of(plan):
        if outcomes.get(e["id"]) == "estimated":
            with contextlib.suppress(KeyError, TypeError):
                out[e["id"]] = {"estimate": dig(output_record, e["estimate"]), "low": dig(output_record, e["interval"]["low"]),
                                "high": dig(output_record, e["interval"]["high"]), "level": e["interval"]["level"]}
    return out


def estimates_in_words(estimates: dict) -> str:
    """`id 1.02 (95 percent interval 0.98 to 1.06)`, for each estimate reported, at the digits its interval supports (0.49.1)."""
    out = []
    for k, v in sorted(estimates.items()):
        try:
            shown = [repr(float(v[x])) for x in ("estimate", "low", "high")]
            d = headline_decimals({"value": v["estimate"], "low": v["low"], "high": v["high"],
                                   "reported": max(len(t.partition(".")[2]) if "e" not in t else 99 for t in shown)})
            out.append(f"{k} {rounded(v['estimate'], d)} ({float(v['level']) * 100:g} percent interval {rounded(v['low'], d)} to {rounded(v['high'], d)})")
        except (KeyError, TypeError, ValueError):
            out.append(f"{k} {v.get('estimate')} ({v.get('low')} to {v.get('high')})")
    return ", ".join(out)


MEMBERS_FILE = "held-out-members.json"  # the members of a random hold-out, written by the unblinding that drew them, for its fetch to read


def random_draw_at_the_unblinding(study: Study, plan: dict, registration: dict, checked: dict | None, factory=None) -> dict | None:
    """The members of a random hold-out, drawn now, once, at the unblinding: from the merge commit GitHub created when the registration
    request was merged, as the platform says in its answer asked at this unblinding, and the proposal's checksum. Nobody
    working on the question knew that commit before the merge, so nobody could choose the members. A practice registration is typed:
    its draw comes from its own log entry, which whoever typed it could have made again, and is marked as one that could be
    chosen. A local registration (local mode) draws from the random value the study's first local registration made outside the agent's sandbox
    and kept in the acts ledger, labelled with that act's standing. A register the platform did not confirm draws nothing. None when
    the plan holds out no random hold-out."""
    rel = ((plan.get("data") or {}).get("held_out") or {}).get("held_out_data")
    if rel is None or held_out_tool().load(study.path(rel)).get("kind") != "random":
        return None
    fresh = held_out_data_of(study, plan)  # refuses a proposal changed, off the record, or drawn when it was proposed
    if (study.d / MEMBERS_FILE).exists():
        raise Refused(f"{MEMBERS_FILE} is already in the study: the members of a random hold-out are drawn by the unblinding, once, and a "
                      "file of members put here beforehand is somebody's choice. Remove it; nothing was unblinded and the unblinding is not used up")
    if route_of(registration) == PULL_REQUEST:
        told = ((checked or {}).get("told") or {}).get("pull_request") or {}
        merge = str((registration["data"].get("merge") or {}).get("commit") or "")
        if not counts(checked) or told.get("merge_commit") != merge:
            raise Refused("a random hold-out is drawn from the merge commit GitHub created for the registration request, as the platform says when "
                          "asked at the unblinding, and the platform did not confirm the registration now: nothing is drawn on a registration it did not confirm. "
                          "Nothing was unblinded and the unblinding is not used up")
        got = held_out_tool().draw_at_the_registration(fresh["proposal"], merge, fresh["sha256"])
        return {**got, "from": "the merge commit of the registration request, as the platform said when asked at this unblinding", "could_be_chosen": False,
                "how_asked": via_words(checked), "stand_in": bool((checked or {}).get("stand_in_for_the_platform"))}
    if route_of(registration) == LOCAL:
        entries, _broken = ledger_entries(ledger_file(study, factory))
        first, standing = first_local_value(study, entries), local_answer(study, registration, factory)["standing"]
        if standing not in LOCAL_CONFIRMED or first is None:
            raise Refused("a random hold-out in local mode is drawn from the random value the study's first local registration made and kept in "
                          "the acts ledger, and " + ("the registration is not in this machine's ledger" if standing not in LOCAL_CONFIRMED else
                                                     "the ledger holds no such value for this study (a registration made by older tools): the "
                                                     "person registers again on this machine")
                          + ". Nothing was unblinded and the unblinding is not used up")
        kept = first["random_hold_out"]
        got = held_out_tool().draw_at_the_local_registration(fresh["proposal"], kept["value"], fresh["sha256"])
        registrations = len(local_registration_entries(study, entries))
        return {**got, "from": f"the random value the first local registration of this study made on this machine, outside the agent's sandbox, kept "
                               f"in the acts ledger (entry {first['hash'][:16]}, {first.get('at')})", "could_be_chosen": False,
                "standing": CONFIRMED_HERE if (first.get("guard") or {}).get("backend") else CONFIRMED_NO_KERNEL,
                "ledger_entry": first["hash"], "local_registrations_of_this_study": registrations,
                **({"proposal_changed_since_that_registration": True} if kept.get("proposal_sha256") != fresh["sha256"] else {})}
    got = held_out_tool().draw_at_the_registration(fresh["proposal"], registration["hash"], fresh["sha256"])
    return {**got, "from": "the practice registration's own log entry (its checksum stands in for a merge commit)", "could_be_chosen": True,
            "practice": "PRACTICE: whoever typed the registration could have typed it again until the members suited them; this draw could be chosen"}


def start_unblinding(study: Study, plan: dict, test: str, by: str, f, factory=None, practice_ok: bool = False) -> tuple:
    """Everything that decides whether an unblinding may start, and the start itself, done while the study log is
    held: two unblindings asked for at the same moment cannot both pass the allowance."""
    spec = plan["tests"][test]
    ev = study.read_held(f)
    registrations = [e for e in ev if e["kind"] == "registration.recorded"]
    if not registrations:
        raise Refused("no registration yet: held-out data is unblinded only after people register the plan and the code")
    registration = registrations[-1]
    if study.plan_sha() != registration["data"]["plan_sha"]:
        raise Refused("the analysis plan changed after the registration")
    refuse_early_scoring(study, plan)  # a forecast (0.62.0): not before its scoring date, and only the forecast as issued
    registered_definition = registration["data"].get("definition") or {}
    here = definition_tool().tree_checksum(Path(factory or FACTORY).resolve())
    tools_here = definition_tool().tools_checksum(TOOL.parent)
    if registered_definition.get("tools") and registered_definition["tools"] != tools_here:
        raise Refused("the tools changed after the registration (the registration binds tools/ with sha256 "
                      f"{str(registered_definition['tools'].get('sha256'))[:16]}, {registered_definition['tools'].get('files')} files; here it is "
                      f"{tools_here['sha256'][:16]}, {tools_here['files']} files): the tools a study is opened with are the tools it was "
                      "registered with. Nothing was unblinded and the unblinding is not used up. Check out the registered tools, or register again")
    links = definition_tool().links_in(Path(factory or FACTORY).resolve())
    if links:
        raise Refused("the factory holds a symlink (" + ", ".join(links[:4]) + "): a factory is the files themselves, "
                      "and a link can be pointed elsewhere without a byte of the tree changing. Nothing was unblinded and the unblinding is "
                      "not used up")
    refuse_unbound(factory, "the unblinding")
    if registered_definition.get("sha256") and registered_definition["sha256"] != here["sha256"]:
        raise Refused("the factory changed after the registration (the registration binds the tree's checksum "
                      f"{registered_definition['sha256'][:16]}, version {registered_definition.get('version')}; the tree here is {here['sha256'][:16]}). "
                      "What changed: " + " | ".join(definition_change_summary(registered_definition, Path(factory or FACTORY)))[:1500]
                      + ". Nothing was unblinded and the unblinding is not used up. The remedy is a new registration on the factory as it is now")
    if route_of(registration) == PULL_REQUEST:
        problems, found = merge_problems(study, registration["data"].get("merge") or {}, "registration-request")
        if not problems and found["sha"] != (registration["data"].get("merge") or {}).get("manifest_sha"):
            problems.append("the manifest in the merge commit is not the one the registration recorded")
        if not problems:
            problems += ["what the merged request binds is not what is here: " + d for d in (request_problems(study, "registration", Path(factory or FACTORY), skip=AFTER_REGISTRATION)
                         or request_problems(study, "registration", Path(factory or FACTORY), merged=found["manifest"], skip=AFTER_REGISTRATION))]
        if problems:
            raise Refused("the registration's merge does not check out: " + "; ".join(problems[:6]) + ". Nothing was unblinded and the unblinding "
                          "is not used up")
    elif route_of(registration) == LOCAL:
        problems = request_problems(study, "registration", Path(factory or FACTORY), skip=AFTER_REGISTRATION)
        ledger_said = local_answer(study, registration, factory)
        if ledger_said["standing"] not in LOCAL_CONFIRMED:
            problems += ledger_said["problems"]
        if not local_declared(factory):
            problems.append("the factory is not in local mode now, and a local registration unblinds held-out data only under a factory in local mode")
        if problems:
            raise Refused("the local registration does not check out: " + "; ".join(problems[:6]) + ". Held-out data is unblinded in local mode only on a "
                          f"registration `{CONFIRMED_HERE}`. Nothing was unblinded and the unblinding is not used up")
    elif not (Study.default_route == PRACTICE or practice_ok or practice_declared(Path(factory or FACTORY), "registration")):
        raise Refused("this study's registration was typed at a command line (a practice registration), and a real study's held-out data is unblinded only "
                      "after a registration that was a pull request merged on the protected branch. " + ROUTES.format(act="registration")
                      + ". To unblind the held-out data of a practice study, say so: `unblind --local-practice`. Nothing was "
                      "opened and the unblinding is not used up")
    code = study.code_hashes(plan)
    if code != registration["data"]["code"]:
        diff = code_difference(registration["data"]["code"], code) or ["the study tool itself (run the unblinding with the tool that was registered)"]
        raise Refused("the code changed after the registration (check out the registered files; a changed neighbour counts, and so does "
                      "anything new that Python could import beside them): " + "; ".join(diff[:6]))
    planted = environment_problems(study, plan, registration)
    if planted:
        raise Refused("a virtual environment folder that `uv run` would use appeared or changed after the registration, and uv runs "
                      "the interpreter inside it: " + "; ".join(planted[:6]) + ". Remove it, or put back the one the registration "
                      "recorded; nothing was unblinded and the unblinding is not used up")
    release = registration["data"].get("release")
    if release:  # the data as it stood when the registration was made, and a release that can be out by now
        changed = working_changed(study, release["working"])
        if changed:
            raise Refused("the working data has changed since the registration: " + "; ".join(changed) + f". The release after {release['cut_off']} "
                          "may have arrived in it, and then the held-out data has been seen. Put back the file as it stood when the registration was "
                          "made, and fetch the release apart from it. Nothing was unblinded and the unblinding is not used up")
        waiting = release_waiting(release, window_for(plan, spec))
        if waiting:
            raise Refused(waiting)
    if by.casefold() in ran_tests(ev):
        raise Refused(f"{by} ran this study's tests or dry runs; the access gate is not the agent that built the "
                      "method. Open the held-out data as another actor")
    started, retried = unblindings_of(ev, test)
    for v in [e for e in ev if e["kind"] == "retry.recorded" and e["data"]["test"] == test and route_of(e) == LOCAL]:
        if local_answer(study, v, factory)["standing"] not in LOCAL_CONFIRMED:
            raise Refused(f"unblinding {v['data']['n']} of {test} was retried on this machine, and the ledger does not hold that retry: it counts "
                          "for nothing. Nothing was unblinded and the unblinding is not used up")
    for v in [e for e in ev if e["kind"] == "retry.recorded" and e["data"]["test"] == test and route_of(e) == PULL_REQUEST]:
        try:
            said = verify_act(study, ev, v, RETRY_ACT, Path(factory or FACTORY))
        except Refused as r:
            said = {"result": NOT_CHECKED, "problems": [str(r)], "stand_in_for_the_platform": PLATFORM_CALL is not None}
        if said.get("result") != VERIFIED or (said.get("stand_in_for_the_platform") and not STAND_INS_COUNT):
            raise Refused(f"unblinding {v['data']['n']} of {test} was retried by a pull request whose people the platform did not confirm when "
                          f"asked now ({said.get('result')}: " + "; ".join(said.get("problems") or [])[:300] + "). A retry is counted only on "
                          "the platform's answer. Nothing was unblinded and the unblinding is not used up")
    used = len(started) - len(retried)
    if used >= study.allowed(plan, test):
        raise Refused(f"the unblindings allowed for {test} are used up ({used} of {study.allowed(plan, test)})")
    data_rel = spec.get("data") or plan["data"]["held_out"]["path"]
    data, rp = study.path(data_rel), study.path(spec["output_record"])
    if data.exists():
        raise Refused("held-out data is already in the workspace; only the access gate fetches it")
    if rp.exists():
        raise Refused(f"a {test} output record already exists; an unblinding writes its own")
    for w in spec.get("writes") or []:
        if study.path(w).exists():
            raise Refused(f"`{w}` already exists; the plan says the unblinding writes it, so it must not be there beforehand")
    in_git, committed = study.committed_log()
    f.seek(0)
    if committed is not None and not f.read().startswith(committed):
        raise Refused("the study log is not a continuation of the committed study log (rewritten or cut short); "
                      "nothing is unblinded from a log that lost events")
    rewritten = log_history_problems(study) if in_git else []
    if rewritten:
        raise Refused(rewritten[0] + "; nothing is unblinded from a log that was rewritten")
    if in_git and registration["hash"] not in (committed or ""):
        if route_of(registration) == LOCAL:  # local mode in its own words (row 1.71; 0.48.1)
            raise Refused("the registration of the plan is not in a commit yet: commit the study and acts/ (`git add -A && git commit`), "
                          "then unblind. Nothing was unblinded")
        raise Refused("the registration is not committed: it lands as a commit (the approved pull request) before the held-out data is unblinded")
    disagree = record_problems(study, ev)
    if disagree:
        raise Refused(disagree[0] + "; nothing is unblinded until the record and the log agree")
    for argv in (spec["fetch"], spec["command"]):  # refuse, without using the unblinding, what could never have started
        if not runnable(study, plan, argv):
            raise Refused(f"`{argv[0]}` is not runnable here; nothing was unblinded and the unblinding is not used up")
    if not_set(spec):
        raise Refused(f"the plan passes {', '.join(not_set(spec))} to this unblinding's commands (`passes_environment`) and it "
                      "is not set in the environment; set it and open again. Nothing was unblinded and the unblinding is not used up")
    if route_of(registration) == PULL_REQUEST:
        # Opened data cannot be un-opened, and a merge found with git is something a clone can make by itself. So the
        # platform is asked now, whatever the log already says, and the answer is logged whichever way it goes.
        try:
            checked = verify_act(study, ev, registration, "registration", Path(factory or FACTORY))
        except Refused as r:
            checked = {"act": "registration", "of": {"seq": registration["seq"], "hash": registration["hash"]}, "result": NOT_CHECKED, "problems": [str(r)], "told": {}, "asked": [],
                       "stand_in_for_the_platform": PLATFORM_CALL is not None}
        study._append(f, by, "act.verification", {**checked, "asked_at": "the unblinding"})
        ev = study.read_held(f)
        if checked.get("stand_in_for_the_platform") and not STAND_INS_COUNT:
            raise Refused("a stand-in for the platform answered in this process, and outside the self-tests of these tools a stand-in's "
                          "answer is no verification: the held-out data is unblinded only on the platform's own answer, asked by the program "
                          "that asks it in a process of its own. Nothing was unblinded and the unblinding is not used up")
        if checked["result"] == REFUTED:
            raise Refused("GitHub did not bear the registration out, and the held-out data is unblinded only on a registration approved and checked: "
                          "its answer: " + " | ".join(checked["problems"][:4]) + ". Nothing was unblinded and the unblinding is not used up")
        if not counts(checked):
            raise Refused(f"the registration stands as `{MERGE_FOUND}`, and the held-out data is unblinded only on a registration approved and checked: "
                          "what is unblinded cannot be blinded again. The platform could not be asked: " + " | ".join(checked["problems"][:3]) + ". Give the "
                          "unblinding a token that may read the repository and a network, or use local mode, where the registration is approved on "
                          "this machine. Nothing was unblinded and the unblinding is not used up")
    wanting, _decisions_of = decision_for_study(study, plan, ev, needs_confirmed=route_of(registration) in (PULL_REQUEST, LOCAL))
    if wanting:
        raise Refused("the held-out data is not unblinded: " + "; ".join(wanting) + ". Nothing was unblinded and the unblinding is not used up")
    drawn = random_draw_at_the_unblinding(study, plan, registration, checked if route_of(registration) == PULL_REQUEST else None, factory)
    n = len(started) + 1
    prior = earlier_unblindings(study, plan, spec, ev)
    if drawn:
        (study.d / MEMBERS_FILE).write_text(json.dumps(drawn, indent=1, sort_keys=True) + "\n")
    before = study.listing()
    started_ev = study._append(f, by, "unblinding.started", {
        "test": test, "n": n, "plan_sha": study.plan_sha(), "code": code, "env": env_stamp(study, plan),
        "registration_route": route_of(registration), "registration_standing": standing_of(ev, registration, checked if route_of(registration) == PULL_REQUEST else
                                                                 local_answer(study, registration, factory) if route_of(registration) == LOCAL else None),
        **({"registration_asked": {"how": via_words(checked), "stand_in": bool(checked.get("stand_in_for_the_platform"))}} if route_of(registration) == PULL_REQUEST else {}),
        **({"random_draw": drawn} if drawn else {}),
        **({"decisions_of_asked_now": _decisions_of} if _decisions_of else {}), "definition_sha": here["sha256"],
        "registration_committed": bool(in_git), "earlier_unblindings_of_this_window": prior, "listing": sorted(before),
        "uv_environments": study.uv_environments() if uses_uv(plan) else {}})
    key = subject_key(plan, spec)
    line = {"study": plan["study"], "dir": study.d.name, "test": test, "key": key, "window": window_for(plan, spec),
            "at": started_ev["at"], "started": f"{started_ev['seq']}:{started_ev['hash']}"}
    try:  # the dataset, where the held-out data was described as STAC, for the record
        cid_ = ((held_out_data_of(study, plan) or {}).get("proposal") or {}).get("stac", {}).get("collection")
    except Refused:
        cid_ = None
    if cid_:
        line["collection"] = cid_
    if is_system_trial(plan):  # a blind test case is made at its own unblinding: each trial is its own subject
        line["study_kind"] = "system_trial"
        line["key"] = json.dumps({"pair": json.loads(key), "sealed at the unblinding": line["started"]}, sort_keys=True)
    with unblindings_path(study).open("a") as rec:
        rec.write(json.dumps(line, sort_keys=True) + "\n")
        rec.flush()
        os.fsync(rec.fileno())
    return n, prior, before, data_rel


def unblinding_report(study: Study, test: str, factory=None) -> list:
    """What came out of the last unblinding of `test`, in the layered shape, for the person. Nothing is asked of the person yet: the finding, its review and the sign-off request come next."""
    plan = checked_plan(study)
    ev = study.events()
    fin = [e for e in ev if e["kind"] == "unblinding.finished" and e["data"]["test"] == test]
    if not fin:
        raise Refused(f"no {test} unblinding has finished")
    d = fin[-1]["data"]
    outcomes = common.outcomes_in_words(dict(sorted((d.get("outcomes") or {}).items()))) if d.get("outcomes") else "no rule could be judged"
    if is_estimate(plan):
        outcomes = estimates_in_words(d.get("estimates") or {}) or "no estimate was reported"
    ran = d.get("exit") == 0
    failed = d.get("fetch_exit") not in (0, None)
    figs = [{"file": f["file"], "caption": f["shows"]} for f in d.get("figures") or []]
    local = local_declared(factory)  # in local mode the answers are the local ones, never a merge (row 1.71; 0.48.1)
    lines = common.layered_summary(local="report" if local else False,
        title=f"What came out: {plan['study']}, unblinding {d.get('n')} of {test}",
        deciding=("Nothing yet. The held-out data was unblinded once" + ((f"; the estimate registered in advance, with no verdict: {words_of(outcomes, 14)}"
                                                                     if is_estimate(plan) else f"; under the registered rules: {words_of(outcomes, 10)}") if ran else
                  "; the fetch failed, and nothing was read." if failed else "; the registered analysis did not finish.")
                  + " You decide at the sign-off."),
        recommend="merge" if ran else "change",
        why=("Read the outcome and the figures; nothing waits on you yet." if ran else "See what failed before anything else."),
        leads_to={"merge": "The finding is written and reviewed, then you are asked to sign it off.",
                  "change": ("Tell the agent what to look at again in the write-up; the unblinding itself is not run again." if ran else
                             "A failed fetch that read nothing can be tried once more, on a request you approve."),
                  "close": ("Nothing is asked of you now; the finding comes to you at the sign-off." if local else
                            "The study closes on what the unblinding gave.")},
        wrong=("Nothing can be undone here: the estimate is final for this data." if is_estimate(plan) else
               "Nothing can be undone here: the outcome is final for this data, and inconclusive is a result."),
        figures=figs, up="../", verdict="Not reviewed yet: the review comes after the finding.",
        tried=f"One unblinding of {test}, as the plan allows; fetch exit {d.get('fetch_exit')}, analysis exit {d.get('exit')}.",
        depends_on=f"{rule_in_words(plan)[0].upper() + rule_in_words(plan)[1:]}; the output record `{d.get('output_record')}`.",
        record=[("The output record", f"../{d.get('output_record')}"), ("The study log", "../study-log.jsonl"), ("The analysis plan", "../analysis-plan.yaml")])
    return lines + [f"Unblinding {d.get('n')} of {test}: fetch exit {d.get('fetch_exit')}, analysis exit {d.get('exit')}. Outcomes: {outcomes}. "
                    "The output record's and the data's checksums are in the study log."]


def cmd_unblinding_report(study: Study, a) -> None:
    text = "\n".join(unblinding_report(study, a.test, getattr(a, "factory", None))).rstrip() + "\n"
    if a.out:
        Path(a.out).write_text(text)
    print(text, end="")


def cmd_unblind(study: Study, a) -> None:
    if a.test not in HELD_OUT_TESTS:
        raise Refused(f"{a.test} is not a test on held-out data")
    study.check_actor(a.by)
    try:
        plan = checked_plan(study)
    except Refused as r:  # ends as every refusal at this step does (0.62.2)
        raise Refused(str(r).rstrip(". ") + ". Nothing was unblinded and the unblinding is not used up") from None
    spec = plan["tests"].get(a.test)
    if not spec:
        raise Refused(f"{a.test} is not in the plan")
    with study.held() as f:
        n, prior, before, data_rel = start_unblinding(study, plan, a.test, a.by, f, getattr(a, "factory", None),
                                                   bool(getattr(a, "local_practice", False)))
    data, rp = study.path(data_rel), study.path(spec["output_record"])
    passes = spec.get("passes_environment") or ()
    mark = len(RUNS)
    fetch_exit = run_argv(study, plan, spec["fetch"], passes, network=True)  # the one command a kernel sandbox lets reach the network
    after = study.listing()
    fetch_wrote = sorted(k for k, v in after.items() if before.get(k) != v)  # new or changed during the fetch
    rel = (study.last("registration.recorded") or {}).get("data", {}).get("release")
    release = release_dates(data, rel, window_for(plan, spec)) if rel and fetch_exit == 0 and data.is_file() else None
    run = fetch_exit == 0 and data.is_file() and not (release or {}).get("refused")
    code = run_argv(study, plan, spec["command"], passes) if run else None
    outcomes, declined = judge(plan, rp, data, code)
    estimates = reported_estimates(plan, rp, outcomes)
    e = study.append(a.by, "unblinding.finished", {"test": a.test, "n": n, "fetch_exit": fetch_exit, "exit": code,
                                                "output_record": spec["output_record"], "output_record_sha": sha_file(rp), "data": data_rel,
                                                "data_sha": sha_file(data), "fetch_wrote": fetch_wrote,
                                                "wrote": {w: sha_file(study.path(w)) for w in spec.get("writes") or []},
                                                "figures": figures_drawn(study, spec)[0],
                                                "env_names": given_names(passes), "ran_in": how_it_ran(mark),
                                                "outcomes": outcomes, "method_declined": declined,
                                                **({"estimates": estimates} if is_estimate(plan) else {}),
                                                **({"release": release} if release else {})})
    if (release or {}).get("refused"):
        raise Refused(f"the data fetched is not the release after {rel['cut_off']} that the plan needs: " + "; ".join(release["refused"])
                      + f". The registered analysis was not run. The unblinding is used up, because the fetched data is in the workspace; this "
                      f"is in the study log ({e['seq']}:{e['hash']})")
    # what a person reads (factory version 0.48.0): the outcome in words, never a dictionary; the release by its dates, its checksum in the log
    print(f"Unblinded: the held-out data (test `{a.test}`) was unblinded once (unblinding {n}). "
          + (f"The estimate registered in advance: {estimates_in_words(estimates) or 'none'}." if is_estimate(plan) else
             f"Outcome under the registered rules: {common.outcomes_in_words(outcomes)}.")
          + (f" The method declined: {declined}." if declined else "")
          + (f" The release after {rel['cut_off']}: {release['first']} to {release['last']}." if release else ""))
    if prior:
        print("This data was already opened by " + ", ".join(str(x["dir"]) for x in prior) + ", so this study is exploratory.")
    if not local_declared(getattr(a, "factory", None)):
        for line in common.post_this(f"{e['seq']}:{e['hash']}", "Post this log fingerprint on the study's tracking issue, where the "
                                                                 "workspace cannot rewrite it:"):
            print(line)


def retryable(study: Study, test) -> tuple:
    """(plan, events, n): the last unblinding of `test`, when it may be retried: it finished, its fetch failed, and no file in the study
    was new or changed during the fetch, so the tool can say nothing was read. Otherwise a refusal that says why it is used up."""
    if test not in HELD_OUT_TESTS:
        raise Refused(f"{test} is not a test on held-out data")
    plan = checked_plan(study)
    ev = study.events()
    started, retried = unblindings_of(ev, test)
    if not started:
        raise Refused(f"no {test} unblinding has been started")
    n = started[-1]["data"]["n"]
    if n in retried:
        raise Refused(f"{test} unblinding {n} is already retried")
    finished = [e for e in ev if e["kind"] == "unblinding.finished" and e["data"]["test"] == test and e["data"].get("n") == n]
    used_up = "it is used up and cannot be retried"
    if not finished:
        raise Refused(f"{test} unblinding {n} was started and never finished: the tool cannot say what it read, so {used_up}")
    c = finished[-1]["data"]
    spec = plan["tests"][test]
    data = study.path(spec.get("data") or plan["data"]["held_out"]["path"])
    present = [x for x in [data, study.path(spec["output_record"])] + [study.path(w) for w in spec.get("writes") or []] if x.exists()]
    if c.get("data_sha") or c.get("exit") is not None or present:
        raise Refused(f"this unblinding read data or ran the registered analysis; {used_up}")
    if not isinstance(c.get("fetch_exit"), int) or c["fetch_exit"] == 0:
        raise Refused(f"the fetch of this unblinding did not fail (exit {c.get('fetch_exit')}): what it fetched may be anywhere, so {used_up}")
    if c.get("fetch_wrote") is None or c["fetch_wrote"]:
        wrote = ", ".join(c.get("fetch_wrote") or ["unknown: the unblinding did not record it"])
        raise Refused(f"files appeared or changed in the study during the fetch ({wrote}): the tool cannot say nothing was read, so {used_up}")
    return plan, ev, n


RETRY_ROUTE = ("in a real study a retry is a pull request: `sf.py request-retry` writes the request, a person approves and merges it on the "
              "protected branch, the job that follows the merge records it, and the platform is asked who approved. Typed at a command line "
              "it is practice: `sf.py record-retry --local-practice --by human:<id> --evidence URL`")


def cmd_retry(study: Study, a) -> None:
    """An unblinding whose fetch failed and left nothing behind may be made again, once a person retries it, on the record. In a real
    study the retry is the merge of a pull request that carries `retry-request/` (`--record-merge`, by the job that follows it);
    typed, it is practice. The tool has to be able to say that nothing was read (`retryable`). An unblinding that was started and
    never finished is used up."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if getattr(a, "record_merge", None):
        record_merged_act(study, a, RETRY_ACT, factory)
        return
    if len(str(getattr(a, "reason", None) or "").split()) < 1:
        raise Refused("`--reason` says what failed")
    if getattr(a, "local", False):
        problems = retry_request_problems(study)
        if problems:
            raise Refused("the retry is made on the retry request as it stands (`sf.py request-retry`), and it does not check out: "
                          + "; ".join(problems[:4]) + ". Nothing was recorded")
        _plan, _ev, n = retryable(study, a.test)
        record_local_act(study, a, "retry.recorded", {"test": a.test, "n": n, "reason": a.reason, "evidence": None}, factory)
        print(f"Unblinding {n} of {a.test} retried on this machine: the fetch read nothing, and it may be tried once more.")
        return
    need_person(a, "retrying an unblinding")
    registration = study.last("registration.recorded")
    if not (getattr(a, "local_practice", False) or Study.default_route == PRACTICE or practice_declared(factory, "registration") or route_of(registration) == PRACTICE):
        raise Refused(RETRY_ROUTE)
    _plan, _ev, n = retryable(study, a.test)
    study.append(a.by, "retry.recorded", {"test": a.test, "n": n, "reason": a.reason, "evidence": a.evidence, "route": PRACTICE})
    print(f"Unblinding {n} of {a.test} retried ({a.reason}) (practice: typed at a command line)")


def retry_manifest(study: Study, test, n, reason) -> dict:
    """What a retry request binds: the study, the plan, the unblinding and its failed fetch, by the event that finished it."""
    ev = study.events()
    fin = [e for e in ev if e["kind"] == "unblinding.finished" and e["data"]["test"] == test and e["data"].get("n") == n]
    return {"schema": "science-factory/retry-request/v1", "act": RETRY_ACT, "study": study.d.name, "plan_sha": study.plan_sha(), "test": test,
            "n": n, "reason": reason, "unblinding": {"seq": fin[-1]["seq"], "hash": fin[-1]["hash"], "fetch_exit": fin[-1]["data"].get("fetch_exit"),
                                                   "fetch_wrote": fin[-1]["data"].get("fetch_wrote")} if fin else None}


def retry_request_problems(study: Study, merged: dict | None = None) -> list:
    """Why a retry request no longer matches the study, in plain words; empty when it does."""
    folder = f"{RETRY_ACT}-request"
    if merged is None:
        try:
            asked = json.loads((study.d / folder / "manifest.json").read_text())
            text = (study.d / folder / "EVIDENCE.md").read_text()
        except (OSError, ValueError):
            return [f"the study holds no readable {folder}/manifest.json and EVIDENCE.md: run `sf.py request-retry`"]
        if asked.get("evidence_summary_sha") != sha_text(text):
            return ["the evidence summary (EVIDENCE.md) is not the one the manifest names: it was edited after the request was prepared"]
    else:
        asked = merged
    if asked.get("act") != RETRY_ACT or asked.get("study") != study.d.name:
        return [f"the request is not a retry request of this study ({study.d.name})"]
    try:
        retryable(study, asked.get("test"))
    except Refused as r:
        return [str(r)]
    here = retry_manifest(study, asked.get("test"), asked.get("n"), asked.get("reason"))
    return manifest_difference({k: v for k, v in asked.items() if k in here}, here)


def retry_top(study: Study, plan: dict, test: str, n: int, reason: str, recommend: str, why: str, asked: list, ev: list, local: bool = False) -> list:
    fin = [e for e in ev if e["kind"] == "unblinding.finished" and e["data"]["test"] == test and e["data"].get("n") == n][-1]
    return common.layered_summary(local="retry" if local else False,
        title=f"Request to retry a failed unblinding: {plan['study']}, unblinding {n} of {test}",
        deciding=(f"Whether to let unblinding {n} of {test} in {plan['study']} be tried once more. Its fetch failed (exit {fin['data'].get('fetch_exit')}) and "
                  "wrote nothing, so no held-out data was read."),
        recommend=recommend, why=why,
        leads_to={"merge": ("Recorded on this machine" if local else f"Recorded, {common.approved_phrase(one_scientist(study))}")
                           + "; then the unblinding is tried once more.",
                  "change": "Nothing is recorded; the agent looks into the failure and asks again.",
                  "close": "Nothing is recorded; the unblinding stays used up."},
        wrong="If the fetch read data the tool cannot see, the same held-out data is unblinded twice. Refusing a clean failure loses it.",
        asked=asked, verdict="No reviewer reads a retry: the tool's checks are below.",
        tried=f"Unblinding {n} was started and finished; its fetch exited {fin['data'].get('fetch_exit')}; the reason given: {reason}",
        depends_on=("The study's files as the unblinding's record shows them: no held-out data, no output record and nothing new or changed during "
                    "the fetch. A fetch that wrote outside the study is not seen."),
        record=[("The study log", "../study-log.jsonl"), ("What the retry binds, by checksum" if local else "What merging binds, by checksum", "manifest.json"),
                ("The analysis plan", "../analysis-plan.yaml")])


def cmd_request_retry(study: Study, a) -> None:
    """An agent writes the request to retry an unblinding whose fetch failed and left nothing behind: retry-request/EVIDENCE.md and
    manifest.json. It records nothing as retried: a person's approval and merge of the pull request is the retry."""
    factory = Path(getattr(a, "factory", None) or FACTORY)
    study.check_actor(a.by)
    recommend, why, asked = recommendation_of(a)
    reason = " ".join(str(getattr(a, "reason", None) or "").split())
    if len(reason.split()) < 3:
        raise Refused("`--reason` says what failed, in a few words")
    plan, ev, n = retryable(study, a.test)
    rules = act_rules(factory, RETRY_ACT)
    manifest = retry_manifest(study, a.test, n, reason)
    manifest.update(log_head={"seq": ev[-1]["seq"], "hash": ev[-1]["hash"]}, prepared={"by": a.by, "at": now()},
                    protected_branch=rules.get("protected_branch"), repository=rules.get("repository"),
                    recommendation={"recommend": recommend, "why": why}, asked=[{"question": q, "answer": x} for q, x in asked])
    local = local_declared(getattr(a, "factory", None))
    details = ["This is a request to retry an unblinding of held-out data whose fetch failed (the factory's retry). Nothing is recorded "
               "by this file: the retry is a person's act, "
               + ("made on this machine with `uv run tools/sf.py retry-unblinding`, in a terminal of their own." if local else
                  "approving and merging the pull request that carries this folder on the protected branch."), "",
               "## What the tool checked", "", f"- unblinding {n} of {a.test} finished, and its fetch failed",
               "- no held-out data, output record or declared output is in the study", "- no file in the study was new or changed during the fetch", "",
               "## The record: the unblinding, as the log has it", "", "```", json.dumps(manifest["unblinding"], indent=1), "```"]
    msha, ssha = write_request(study, f"{RETRY_ACT}-request", readable_top(retry_top(study, plan, a.test, n, reason, recommend, why, asked, ev, local_declared(getattr(a, "factory", None))), why) + details, manifest, a.by)
    study.append(a.by, "retry.requested", {"manifest_sha": msha, "summary_sha": ssha, "test": a.test, "n": n})
    print(f"retry request written: {study.d.name}/retry-request/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). Nothing is retried: "
          + ("the person reads it and makes the retry on this machine" if local else "a person's approval and merge of the pull request that carries it is the retry"))
    for line in request_commands(study, RETRY_ACT, manifest.get("protected_branch"), getattr(a, "factory", None)):
        print(line)


def standing_unblindings(ev: list) -> list:
    """Unblindings that were started and not retried, finished or not: each one used the data up."""
    retries = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "retry.recorded"}
    return [e for e in ev if e["kind"] == "unblinding.started" and (e["data"]["test"], e["data"]["n"]) not in retries]


def last_live_unblinding(ev: list):
    retries = {(e["data"]["test"], e["data"]["n"]) for e in ev if e["kind"] == "retry.recorded"}
    live = [e for e in ev if e["kind"] == "unblinding.finished" and (e["data"]["test"], e["data"].get("n")) not in retries]
    return live[-1] if live else None


def cmd_review(study: Study, a) -> None:
    ev = study.events()
    if a.by.casefold() in involved(ev):
        raise Refused("this actor ran part of the study, wrote its finding or decided on it; a review agent that did "
                      "none of it reviews it (names are compared without regard to case)")
    if a.verdict not in ("approve", "block"):
        raise Refused("verdict is approve or block")
    if not any(e["kind"] == "unblinding.finished" for e in ev):
        raise Refused("the held-out data has not been unblinded yet; there is nothing to review")
    f = Path(a.file).resolve()
    if not f.is_file():
        raise Refused("the verdict file does not exist")
    text = f.read_text(errors="replace")
    bias = bias_review_problem(ev, text)  # factory version 0.55.0: a review of the scientist's own claim speaks to confirmation bias
    if bias:
        raise Refused(bias + ". Nothing was recorded")
    points = None
    if common.POINTS_SANDBOX in [ln.strip() for ln in text.splitlines()]:  # a study's review may sort its points by consequence, as a preliminary result's must
        points, problem = common.review_points(text)
        if problem:
            raise Refused(problem + ". Nothing was recorded")
        changes = [p["n"] for p in points if p["weight"] == common.CHANGES]
        if a.verdict == "block" and not changes:
            raise Refused("a block is given only when at least one point is major; a review whose points are all minor (a number "
                          "or a word put in order) approves, with its minor points listed. Nothing was recorded")
        if a.verdict == "approve" and changes:
            raise Refused(f"point(s) {', '.join(map(str, changes))} change the conclusion, so the verdict is block. Nothing was recorded")
    page = result_written(ev)  # the result page is reviewed with the finding (factory version 0.49.0)
    if page and a.verdict == "approve":
        why = result_in_force_problem(study, study.plan(), ev, getattr(a, "factory", None))
        if why:
            raise Refused(why + ". The review covers the page as it was written; nothing was recorded")
    (study.d / "verdicts").mkdir(exist_ok=True)
    dest = study.d / "verdicts" / f"{len(ev):03d}-{f.name}"  # never overwrites an earlier verdict
    shutil.copyfile(f, dest)
    study.append(a.by, "review.verdict", {"verdict": a.verdict, "file": f"verdicts/{dest.name}", "sha": sha_file(dest),
                                          **({"points": points} if points is not None else {}),
                                          **({"result_sha": page["data"]["sha"]} if page else {})})
    live = last_live_unblinding(ev)
    attached = any(e["kind"] == "finding.attached" and live and e["seq"] > live["seq"] for e in ev)
    print(f"review: {a.verdict}" + ("" if attached else " (recorded before any finding was attached: the study is ready for the "
                                                       "responsible scientist only after a verdict that follows the finding)"))
    said = study_overclaiming(study, Path(getattr(a, "factory", None) or FACTORY))
    for line in flags_in_words([f for f in (said or {}).get("flags") or [] if f["what"] == f"verdicts/{dest.name}"]):
        print(f"overclaiming check (a warning, not a refusal): {line}")


def cmd_note(study: Study, a) -> None:
    """A note raised in a study (tools/parts/sf/shared.py holds notes once, for a study and an exploratory study)."""
    note = raise_note(study, study.events(), a, study.append)
    print(f"note {note['id']} recorded ({a.kind}: {a.about})")


def cmd_curation_list(study: Study, a) -> None:
    """The study's open notes for the curating agent, with the standings of its acts and what a page drafted from it says of them."""
    ev = study.events()
    listed = curation_notes(study, ev)
    out = {"study": study.d.name, "generated": now(), **listed,
           "acts": standings(ev, live_acts(study)),
           "what_a_draft_says_of_this_study": ("a page drafted from this study says how its two acts stand, in these words: "
                                               + finding_line(ev, live=live_acts(study))),
           "contract": "the curating agent drafts at status draft with its own generated event; "
                       "it never merges and never signs"}
    json_file(study.d / "curation-list.json", out)
    print(f"curation list: {out['open_notes']} open note(s) across {len(out['by_subject'])} subject(s)")


# ---- local mode: one plain command per act ----------------------------------------
# The person's act in local mode is one short command with nothing to look up (factory version 0.47.0): run in the repository, it
# finds the request that waits, takes the person's name from git's own settings, shows the summary of the request and
# asks on the person's terminal. The guarantee stays the ledger, which the agent's sandbox cannot write; the question on a
# terminal is the person's moment to read, and a shell with no terminal (an agent's) cannot answer it.
PLAIN_ACTS = {"register": "registration", "sign-off": "sign-off", "retry-unblinding": RETRY_ACT}
PLAIN_COMMAND = {act: f"uv run tools/sf.py {name}" for name, act in PLAIN_ACTS.items()}
PLAIN_ASKED = {"registration": ("registration.requested", "registration.recorded"), "sign-off": ("sign-off.requested", "sign-off.recorded"),
               RETRY_ACT: ("retry.requested", "retry.recorded")}
PLAIN_WHAT = {"registration": "registering the plan", "sign-off": "the sign-off", RETRY_ACT: "the retry of a failed unblinding"}  # in the scientist's words (0.48.0)
NO_TERMINAL = ("this command asks you on your terminal, and there is none here (an agent's shell has none): run it yourself in a "
               "terminal of your own, in the repository, outside the agent's session. Nothing was recorded")


def repository_top(start: Path) -> Path:
    """The top of the git work tree that holds `start`, or `start` itself outside one."""
    got = git("-C", str(start), "rev-parse", "--show-toplevel")
    return Path(got.stdout.strip()).resolve() if got and got.returncode == 0 and got.stdout.strip() else Path(start).resolve()


def actor_from_git(top: Path) -> tuple:
    """(human:<id>, which of git's settings gave it): user.email when it makes an id, else user.name made into one."""
    import unicodedata

    def setting(name: str) -> str:
        got = git("-C", str(top), "config", "--get", name)
        return got.stdout.strip() if got and got.returncode == 0 else ""
    email, name = setting("user.email"), setting("user.name")
    if email and ACTOR.fullmatch(f"human:{email}") and f"human:{email}".lower() not in PLACEHOLDER_ACTORS:
        return f"human:{email}", "git's user.email"
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9_.-]+", "-", plain).strip("-.")
    if slug and f"human:{slug}" not in PLACEHOLDER_ACTORS:
        return f"human:{slug}", f"git's user.name, {name}"
    raise Refused("git does not know who you are here. Set it once, in your terminal: `git config --global user.name \"Your Name\"` "
                  "and `git config --global user.email you@example.org`; or say who acts with `--by human:<your-id>`. Nothing was recorded")


def ask_the_person(question: str) -> str:
    """What the person types on their terminal, after `question`; refused where there is no terminal."""
    if not (sys.stdin and sys.stdin.isatty()):
        raise Refused(NO_TERMINAL)
    if os.name != "posix":
        return input(question).strip()
    try:
        fd = os.open("/dev/tty", os.O_RDWR | getattr(os, "O_NOCTTY", 0))
    except OSError:
        raise Refused(NO_TERMINAL)
    try:
        os.write(fd, question.encode())
        got = b""
        while not got.endswith(b"\n"):
            chunk = os.read(fd, 1)
            if not chunk:
                break
            got += chunk
        return got.decode(errors="replace").strip()
    finally:
        os.close(fd)


def plain_waiting(top: Path, act: str) -> list:
    """The studies under `top`/studies whose request for `act` waits on a person: written, with no act after it, not closed."""
    asked_kind, made_kind = PLAIN_ASKED[act]
    out = []
    for log in sorted((top / "studies").glob("*/study-log.jsonl")) if (top / "studies").is_dir() else []:
        try:
            study = Study(log.parent)
            ev = study.events()
        except Refused:
            continue
        last = lambda kind: next((e for e in reversed(ev) if e["kind"] == kind), None)  # noqa: E731
        asked, made = last(asked_kind), last(made_kind)
        if asked and not last("study.closed") and not (made and made["seq"] > asked["seq"]):
            out.append(study)
    return out


def ledger_writable(study, factory) -> None:
    """Refused, before the person is asked anything, where the ledger cannot be written (inside the agent's sandbox). Nothing is
    written to the ledger here."""
    path = ledger_file(study, factory)
    try:
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            open(path, "a", encoding="utf-8").close()
        else:
            fd, probe = tempfile.mkstemp(dir=path.parent, prefix=".can-write-")
            os.close(fd)
            os.unlink(probe)
    except OSError as err:
        raise Refused(f"this machine's record of approvals cannot be written here ({err.strerror}): this command is running inside the "
                      "agent's sandbox, which may read it and never write it. Run it in a terminal of your own, outside the agent's "
                      "session. Nothing was recorded")


def cmd_plain_act(a) -> None:
    """`sf.py register`, `sign-off` or `retry-unblinding`: the person's act in local mode, one short command run in the repository."""
    act = PLAIN_ACTS[a.cmd]
    factory = Path(getattr(a, "factory", None) or FACTORY)
    if not local_declared(factory):
        raise Refused(f"`sf.py {a.cmd}` is the person's command in local mode, and this factory is not in local mode: here {PLAIN_WHAT[act]} "
                      "is a pull request a person approves and merges on the platform (docs/FOR-SCIENTISTS.md). Nothing was recorded")
    top = repository_top(Path.cwd())
    waiting_ = [Study(a.study)] if getattr(a, "study", None) else plain_waiting(top, act)
    if getattr(a, "study", None) and waiting_[0].d not in [s.d for s in plain_waiting(waiting_[0].d.parent.parent, act)]:
        raise Refused(f"{waiting_[0].d.name} has no request for {PLAIN_WHAT[act]} waiting. Nothing was recorded")
    if not waiting_:
        print(f"Nothing waits for {PLAIN_WHAT[act]} here: no study in this repository has a request for it that is not yet made. "
              "The agent writes the request first. Nothing was recorded")
        return
    ledger_writable(waiting_[0], factory)
    if not (sys.stdin and sys.stdin.isatty()):
        raise Refused(NO_TERMINAL)
    study = waiting_[0]
    if len(waiting_) > 1:
        print(f"{len(waiting_)} requests wait for {PLAIN_WHAT[act]}:")
        for i, s in enumerate(waiting_, 1):
            text = (s.d / f"{act}-request" / "EVIDENCE.md").read_text(errors="replace") if (s.d / f"{act}-request" / "EVIDENCE.md").is_file() else ""
            print(f"  {i}. {s.d.name}: {(text.splitlines() or ['(no request text)'])[0].lstrip('# ').strip()}")
        pick = ask_the_person(f"Which one? Type its number (1 to {len(waiting_)}), or nothing to stop: ")
        if not pick.isdigit() or not 1 <= int(pick) <= len(waiting_):
            print("Nothing was recorded")
            return
        study = waiting_[int(pick) - 1]
    folder = study.d / f"{act}-request"
    problems = retry_request_problems(study) if act == RETRY_ACT else request_problems(study, act, factory)
    if problems:
        raise Refused(f"the request in {study.d.name} no longer matches the files ({'; '.join(problems[:3])}): the agent writes it again. "
                      "Nothing was recorded")
    asked = json.loads((folder / "manifest.json").read_text())
    by, source = (a.by, "--by") if getattr(a, "by", None) else actor_from_git(top)
    if not str(by).startswith("human:"):
        raise Refused(f"{PLAIN_WHAT[act]} is a person's act, under human:<your id>; {by} is not. Nothing was recorded")
    Study.check_actor(by)
    page = study.d / RESULT_FILE
    if act == "sign-off" and page.is_file():  # factory version 0.49.1: the result page first, as the request shows it (decision 26)
        print("\n".join(ln for ln in page.read_text(errors="replace").splitlines()))
        print("")
    so_far = [ln for ln in (folder / "EVIDENCE.md").read_text().splitlines() if ln.startswith("**The estimate so far.**")]
    if act == "registration" and so_far:  # factory version 0.49.1: the preliminary result the plan comes from, as the request shows it above the decision
        print(so_far[0])
        print("")
    print(common.summary_part((folder / "EVIDENCE.md").read_text()))
    print("")
    print(f"The whole request, with its figures, is in {folder.relative_to(top) if folder.is_relative_to(top) else folder}/EVIDENCE.md.")
    print(f"You act as {by.partition(':')[2]} (from {source}).")
    decision = asked.get("decision")
    question = {"registration": "Approve? [y/N] ", RETRY_ACT: "Approve the retry of the unblinding whose fetch failed? [y/N] ",
                "sign-off": "Sign off? [y/N] " if decision == "signed" else "Record that you decline to sign off? [y/N] "}[act]
    if ask_the_person(question).lower() not in ("y", "yes"):
        print("Nothing was recorded")
        return
    plain = argparse.Namespace(by=by, local=True, local_practice=False, factory=str(factory), evidence=None, record_merge=None,
                               platform_record=None, model=None, cost=None, anchor=None, comment=None, decision=decision,
                               test=asked.get("test"), reason=asked.get("reason"))
    study.model = None
    {"registration": cmd_registration, "sign-off": cmd_sign_off, RETRY_ACT: cmd_retry}[act](study, plain)
