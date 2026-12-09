# The self-test of tools/explore.py, moved out of it unchanged. Not a tool and not a module of its own: `explore.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in explore.py's own globals, so every name here is the tool's, as it was when this stood in the file.

class A:
    def __init__(self, **kw):
        defaults = dict(by="agent:tester-analysis", how="a later period", held_out_window="2025-04-28:", working_window="2024-01-01:2024-12-31",
                        held_out_sites=None, held_out_release=None, release_cut_off=None, held_out_data_path=None, nothing_held_out=None, time_keys=None,
                        subject="reach_id=R1,gauge=G1", working="calendar 2024", why="the next period, never read", studies=None,
                        asked_by=None, question="How well does A follow B?", id="EXPLORATION-T", request=None, anchor=None,
                        why_analysis=None, analysis=None, alternative=None, evidence=None, file=None, summary=None, comment=None, ref=None,
                        bundle=[], drafts=[], tag=[], takes=None, boundary_from=None, depth=None, old=None, new=None,
                        also_reads=None, variant=None, reviewer=None, working_data=None, read_preliminary_result=None, held_out_data=None, answer=None, direction=None,
                        reason=None, expertise=None, local_practice=None, told_by=None, report_only=None, export=None,
                        in_words=None,
                        notebook=None, data=None, port=None, idle_minutes=60,
                        recommend="merge", asked=None)  # `why` above also serves as the reason of a recommendation
        self.__dict__.update(defaults)
        self.__dict__.update(kw)


# The self-tests' way to start an exploratory study from what they name in words (a later period's window, sites, a release and
# its cut-off), now that a start holds out only a proposal: a STAC description that says it is written here (the working
# Item's files are the working data the start declares, by checksum), the proposal is made from it by tools/held_out.py
# and recorded beside the workspace's studies, and the start is given the proposal. A start that names a proposal or
# no held-out data is passed on as it is. Not part of the tool.
TYPED_KINDS = {"a later period": "later-period", "sites never unblinded": "another-site", "a new release": "next-release",
               "a random hold-out": "random", "a period of contrasting conditions": "contrasting-conditions",
               "a different instrument or record": "another-record", "forecasts scored later": "forecasts-scored-later"}


@contextlib.contextmanager
def _as_refused(theirs):
    """The held-out-data tool's refusal, as this tool's, so that a check reads it the way it reads the start's."""
    try:
        yield
    except theirs as r:
        raise Refused(str(r))


def _start_typed(x, a) -> None:
    import io
    typed = {k: getattr(a, k, None) for k in ("how", "held_out_window", "held_out_sites", "held_out_release", "release_cut_off", "why")}
    if getattr(a, "held_out_data", None) or getattr(a, "nothing_held_out", None):
        return cmd_start(x, a)
    how, w = typed["how"] or "a later period", typed["held_out_window"]
    kind = TYPED_KINDS.get(how, how)
    need = (held_out_tool().KINDS.get(kind) or (None, None, None, None))[3]
    if need == "window" and not w:
        return cmd_start(x, a)  # nothing names what is held out: the start's own refusal
    subject = parse_subject(a.subject) if a.subject else {"case": "none"}
    items, releases, extra = [], [], {}
    if need == "window":
        start_, _, end_ = str(w).partition(":")
        day0 = (dt.date.fromisoformat(start_) - dt.timedelta(days=1)).isoformat()
        items = [{"id": "working", "start": "2000-01-01", "end": day0, "count": 10}]
        if kind != "forecasts-scored-later":
            items.append({"id": "fresh", "start": start_, "end": end_ or start_, "count": 10})
        extra = {"from_": start_, "until": end_ or None}
    elif need == "sites":
        names = [s.strip() for s in str(typed["held_out_sites"] or "").split(",") if s.strip()]
        items = [{"id": "working-site", "site": "WORKING-SITE", "start": "2024-01-01", "end": "2024-12-31", "count": 10}] + [
            {"id": f"site-{s}", "site": s, "start": "2024-01-01", "end": "2024-12-31", "count": 10} for s in names]
        extra = {"sites": ",".join(names)}
    elif kind == "next-release":
        name = (typed["held_out_release"] or ["next"])[0]
        cut = typed["release_cut_off"]
        # with no cut-off named, a description the cut-off cannot be fixed from: no Item outside the release, and no `after`
        items = [{"id": "working", "start": "2000-01-01", "end": cut} if cut else {"id": "release", "release": name, "start": "2025-01-01", "end": "2025-01-31"}]
        releases = [{"name": name, **({"after": cut} if cut else {}), "cadence": "monthly"}]
        extra = {"release": name}
    elif kind == "another-record":
        names = list(typed["held_out_release"] or [])
        items = [{"id": "working", "series": "working-record", "start": "2024-01-01", "end": "2024-12-31"}] + [
            {"id": f"record-{r}", "series": r, "start": "2024-01-01", "end": "2024-12-31"} for r in names]
        extra = {"records": ",".join(names)}
    else:  # random, and a way that is no kind: the proposal's own refusal, or the start's
        items = [{"id": f"i{n}", "site": f"S{n}", "start": "2024-01-01", "end": "2024-12-31"} for n in range(10)]
    ws = x.d.parent.parent
    here = ws / "metadata-for-the-self-test"
    name_ = f"{x.d.name}-{len([d for d in here.iterdir() if d.is_dir()]) if here.is_dir() else 0}"
    files = []
    for w_ in getattr(a, "working_data", None) or []:
        w_ = Path(w_)
        files += sorted(f for f in w_.rglob("*") if f.is_file()) if w_.is_dir() else ([w_] if w_.is_file() else [])
    working_ids = [it["id"] for it in items if it["id"] in ("working", "working-site")]
    meta = stac_tool().as_stac(here / name_, {"what": "metadata the self-test writes for one start", "subject": subject, "items": items,
                                               **({"releases": releases} if releases else {})}, assets={i: files for i in working_ids})
    out = here / f"{name_}.yaml"
    fd = held_out_tool()
    with contextlib.redirect_stdout(io.StringIO()), _as_refused(fd.Refused):
        fd.cmd_propose(fd.A(metadata=str(meta), kind=kind, what="what the start names", why=typed["why"] if typed["why"] is not None else "the next period, never read",
                            unfair="u", studies=str(ws / "studies"), out=str(out),
                            by="agent:tester-analysis", model="selftest-model", **extra))
    a.held_out_data = str(out)
    return cmd_start(x, a)


def _refusal(fn, *args) -> str:
    try:
        fn(*args)
    except Refused as r:
        return str(r) or "refused"
    return ""


def selftest() -> int:
    import io
    import urllib.request
    results = []
    sf.Study.default_model = "selftest-model"  # every agent event of this self-test is written under this name, except where a check says otherwise
    sf.PLATFORM_CALL = sf._dead_platform  # no self-test asks a platform; a check that needs an answer puts a stand-in here
    sf.STAND_INS_COUNT = True  # inside this self-test a stand-in's `verified` counts; each answer is still marked as a stand-in's

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    tmp = Path(tempfile.mkdtemp(prefix="explore-selftest-")).resolve()
    try:
        work = tmp / "work"
        (work / "explorations").mkdir(parents=True)
        req = tmp / "request.md"
        req.write_text("# Request\n\nHow well does A follow B, and where does it not?\n")
        bundle = tmp / "bundle"
        (bundle / "gotchas").mkdir(parents=True)
        (bundle / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# toy bundle\n')
        (bundle / "gotchas" / "follow-datum.md").write_text(
            "---\ntype: dataset-gotcha\nspheres: [hydrosphere]\ntitle: \"A and B are on different datums\"\n"
            "description: \"how A follows B is not a level\"\ntags: [a, b, datum, follow]\n"
            "generated: { by: claude-code/test, at: 2026-01-01T00:00:00Z }\nverified: { by: human:toy-responsible-scientist, at: 2026-01-02T00:00:00Z }\n"
            "status: stable\n---\n\n# A and B\n\nScore changes, not levels. The two sit 0.44 km apart.\n")
        page = bundle / "gotchas" / "follow-datum.md"

        def known(x_: Exploration) -> None:
            quiet(cmd_known, x_, A(bundle=[str(bundle)], question=None))
            quiet(cmd_read, x_, A(concept=str(page), takes="score changes, not levels"))

        data = tmp / "a_b_2024.json"
        data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"}, "retrieved": "2026-09-08T00:00:00Z",
                                    "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "a": m * 1.0, "b": m * 1.1} for m in range(1, 13)]}))
        later = tmp / "a_b_later.json"
        later.write_text(json.dumps({"rows": [{"time": "2025-06-01T00:00:00Z", "a": 1.0, "b": 1.0}]}))
        declared = tmp / "a_b_declared.json"
        declared.write_text(json.dumps({"window": {"start": "2025-01-01", "end": "2025-12-31"}, "rows": []}))

        def fresh(name: str, reviewer: str | None = "agent:tester-review", **kw) -> Exploration:
            x = Exploration(work / "explorations" / name)
            kw.setdefault("working_data", [str(data)])  # the one file of working data these exploratory studies declare
            quiet(_start_typed, x, A(request=str(req), id=name, **kw))
            if reviewer:  # the coordinating step names the reviewer before any preliminary result exists
                quiet(cmd_reviewer, x, A(by="agent:tester-coordinating", reviewer=reviewer))
            return x

        PERSON = "human:throwaway-placeholder"  # nobody: the only person's name these self-tests type, in a scratch folder

        def decision(x_: Exploration, answer: str = "worth-testing", **kw) -> str:
            """A person's decision, typed (practice), on the preliminary result as it stands."""
            return said(cmd_decision, x_, A(**{"by": PERSON, "answer": answer, "read_preliminary_result": sf.sha_file(x_.d / "preliminary-result.json"), "local_practice": True, **kw}))

        def judged(x_: Exploration, choice: str) -> None:
            """The judgement call on a choice that would change the answer, put to the scientist and answered (factory version 0.46.0)."""
            cf_ = x_.d.parent / f"call-{x_.d.name}-{choice}.yaml"
            cf_.write_text(yaml.safe_dump({**RC_CALL, "choices": [choice]}))
            quiet(cmd_ask_the_scientist, x_, A(by="agent:tester-coordinating", file=str(cf_)))
            quiet(cmd_told_the_agent, x_, A(by="agent:tester-coordinating", about="judgement-call", call=f"CALL-{count(x_.events(), 'judgement.asked'):03d}",
                                            told_by=RC_PERSON, in_words="drop the degraded passes, they are noise"))

        def end_rounds(x_: Exploration) -> None:
            """The scientist ends the review rounds, told to the agent (factory version 0.46.0), so that the decision is asked on a preliminary result
            whose last review found holes."""
            quiet(cmd_told_the_agent, x_, A(by="agent:tester-coordinating", about="end-reviews", told_by=RC_PERSON,
                                            in_words="enough review rounds, I will weigh the holes", read_preliminary_result=sf.sha_file(x_.d / "preliminary-result.json")))

        def RA(x_: Exploration, **kw) -> A:
            """The arguments of a review, with the preliminary result the reviewer read: the one on file, unless a check says otherwise."""
            return A(**{"read_preliminary_result": sf.sha_file(x_.d / "preliminary-result.json"), **kw})

        def script(x: Exploration, name: str, body: str) -> str:
            (x.d / "analyses" / name).write_text(body)
            return f"analyses/{name}"

        def analysis(x: Exploration, words: list, why: str = "to see how A follows B", by: str = "agent:tester-analysis"):
            return said(cmd_run, x, A(argv=["--", *words], why=why, by=by))

        # ---- the model that wrote each event ----------------------------------------------------------
        sf.Study.default_model = None
        (tmp / "work-models" / "explorations").mkdir(parents=True)
        try:
            xm = Exploration(tmp / "work-models" / "explorations" / "E-MODEL")
            ok("an agent that names no model cannot start an exploratory study: no event is written (the command line refuses before anything is)",
               "names the model that wrote it" in said(_start_typed, xm, A(request=str(req), id="E-MODEL")) and xm.events() == [])
            shutil.rmtree(xm.d, ignore_errors=True)
            shutil.rmtree(tmp / "work-models" / "studies", ignore_errors=True)
            xm.model = "claude-sonnet-5-5"
            quiet(_start_typed, xm, A(request=str(req), id="E-MODEL"))
            ok("an agent's event in the exploratory study log records the model its caller declared, and status shows it",
               xm.events()[0]["model"] == "claude-sonnet-5-5" and stage_of(xm)["models_recorded"]["by_actor"] == {xm.events()[0]["actor"]: ["claude-sonnet-5-5"]})
            xm.model = None
            ok("a later event by an agent with no model is refused", "names the model that wrote it" in said(
                cmd_note, xm, A(by="agent:tester-analysis", kind="missing", about="a", text="b", evidence=None)))
            for left in (xm.d / "notes").glob("NOTE-*"):  # the command line refuses before a note file is written; called directly, the file is left
                left.unlink()
            quiet(cmd_note, xm, A(by="human:tester", kind="missing", about="a", text="a person's note", evidence=None))
            ok("a person exploring needs no model, and the event carries none", "model" not in xm.events()[-1] and check_log(xm) == [])
            ev_ = xm.events()
            body_ = {"seq": len(ev_), "at": sf.now(), "actor": "agent:quiet", "kind": "remark.added", "data": {"way": WAY, "text": "by hand"}}
            with xm.log.open("a") as f_:
                f_.write(json.dumps({**body_, "prev": ev_[-1]["hash"], "hash": sf.Study._digest(ev_[-1]["hash"], body_)}, sort_keys=True) + "\n")
            ok("an agent event with no model, added by hand with the right hash, fails the log check", any("names no model" in q for q in check_log(xm)))
        finally:
            sf.Study.default_model = "selftest-model"
        cli = subprocess.run([sys.executable, str(HERE / "explore.py"), "note", "--exploration", str(work / "explorations" / "E-CLI"), "--by", "agent:x",
                              "--kind", "missing", "--about", "a", "--text", "b"], capture_output=True, text=True)
        ok("on the command line an agent with no --model is refused before anything is written",
           cli.returncode == 2 and "names the model that wrote it" in cli.stderr and not (work / "explorations" / "E-CLI").exists())

        # ---- the start: data is held out first -------------------------------------------------------
        x0 = Exploration(work / "explorations" / "E-NONE")
        ok("start is refused when no data is held out: it names a proposal of the held-out data or says why nothing can be",
           "says what it holds out before it analyses" in said(_start_typed, x0, A(request=str(req), held_out_window=None)))
        ok("a refused start writes nothing", not x0.log.exists() and not (work / "studies" / "unblindings.jsonl").exists())
        ok("start is refused when the way of holding out is not one of the listed ways: no proposal is made of a kind the one list lacks",
           "`--kind` is one of" in said(_start_typed, x0, A(request=str(req), how="my own way")) and not x0.log.exists())
        ok("start is refused when the working window overlaps what is held out",
           "overlap" in said(_start_typed, x0, A(request=str(req), working_window="2025-01-01:2025-12-31")))
        ok("start is refused without a request", "request" in said(_start_typed, x0, A(request=None)))
        ok("start is refused without a reason for what is held out: the proposal it holds out is not made without one",
           "`--why` is written in words" in said(_start_typed, x0, A(request=str(req), why="")) and not x0.log.exists())
        ok("start is refused when the question is not a question", "not a question" in said(_start_typed, x0, A(request=str(req), question="Look at A")))
        ok("start is refused for a name that is not an actor", "actor" in said(_start_typed, x0, A(request=str(req), by="someone")))
        # ---- the held-out data proposed from metadata (tools/held_out.py) and held out at the start --------
        fdt = held_out_tool()
        fwork = tmp / "work-fresh"  # a record of its own, so these starts touch nothing the checks below read
        (fwork / "explorations").mkdir(parents=True)
        meta = stac_tool().as_stac(tmp / "fd-metadata", {"subject": {"reach_id": "R9", "gauge": "G9"}, "items": [
            {"id": f"USGS-0{n}-{y}", "site": f"USGS-0{n}", "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 10}
            for n in range(1000001, 1000011) for y in (2025, 2026)]})

        def proposal(name: str, **k) -> Path:
            out = tmp / "proposals" / f"{name}.yaml"
            quiet(fdt.cmd_propose, fdt.A(metadata=str(meta), what="w", why="y", unfair="u", studies=str(fwork / "studies"), out=str(out), **k))
            return out
        xr = Exploration(fwork / "explorations" / "E-RANDOM")
        typed_ = io.StringIO()
        with contextlib.redirect_stderr(typed_):
            try:
                build_parser().parse_args(["start", "--exploration", str(xr.d), "--by", "agent:x", "--id", "E", "--question", "q?", "--request", str(req),
                                           "--subject", "reach_id=R9,gauge=G9", "--how", "a random hold-out", "--held-out-sites", "USGS-01000001"])
                typed_code = None
            except SystemExit as gone:
                typed_code = gone.code
        ok("a random hold-out cannot be typed: the start has no option that names what is held out, only `--held-out-data`, so a typed one "
           "is refused before anything runs", typed_code == 2 and "unrecognized arguments" in typed_.getvalue() and not xr.log.exists())
        rp = proposal("random", kind="random", fraction=0.3)
        pool = fdt.load(rp)["draw"]["drawn_from"]
        ok("A4-06: a random hold-out is drawn at the registration of a confirmatory study, so an exploratory study cannot start on one: whatever sites it "
           "names, the members are not drawn yet, and nothing is started",
           all("drawn only at the registration" in said(_start_typed, xr, A(request=str(req), how="a random hold-out", held_out_window=None,
                                                                   subject="reach_id=R9,gauge=G9", held_out_sites=sites, held_out_data=str(rp)))
               for sites in (",".join(pool[:3]), ",".join(pool[1:4]), ",".join(pool)))
           and not xr.log.exists())
        lp = proposal("later", kind="later-period", from_="2026-01-01")
        xl = Exploration(fwork / "explorations" / "E-LATER")
        ok("a proposal is held out for its own subject: a start that names another subject is refused, and nothing is started",
           "is not the subject of the proposal" in said(_start_typed, xl, A(request=str(req), subject="reach_id=R8,gauge=G8", held_out_data=str(lp),
                                                                           working_window=None)) and not xl.log.exists())
        lp2 = tmp / "proposals" / "later-edited.yaml"
        lp2.write_text(lp.read_text().replace("what: w", "what: a wider window, edited by hand"))
        ok("a proposal edited after the tool wrote it is refused at the start: it is not on the record beside the studies",
           "not on the record" in said(_start_typed, xl, A(request=str(req), subject="reach_id=R9,gauge=G9", held_out_data=str(lp2),
                                                        working_window=None)))
        ok("a proposal is held out as it was proposed: the start takes its window, subject and reason from it, and nothing typed",
           said(_start_typed, xl, A(request=str(req), subject=None, held_out_data=str(lp), working_window=None, held_out_window="2025-06-01:",
                                    why="a reason typed beside the proposal")) == ""
           and xl.held_out()["window"]["start"] == "2026-01-01" and xl.held_out()["window"].get("open_ended")
           and xl.held_out()["why"] == "y" and xl.held_out()["subject"] == {"reach_id": "R9", "gauge": "G9"})
        early = tmp / "held" / "later.json"
        early.parent.mkdir()
        early.write_text("{}")
        ok("start is refused when the held-out data is already in the workspace",
           "already here" in said(_start_typed, x0, A(request=str(req), held_out_data_path=[str(early)])))
        early.unlink()
        x = fresh("E-1", held_out_data_path=[str(early)])
        record = work / "studies" / "unblindings.jsonl"
        lines = record_lines(record)
        ok("start writes what is held out to the record beside the studies",
           any(ln.get("kind") == "held-out" and ln["held_out"]["window"]["start"] == "2025-04-28" for ln in lines))
        ok("start writes what will be explored to the same record, in the form the study tool reads",
           any(ln.get("kind") == "explored" and ln.get("key") == subject_key({"reach_id": "R1", "gauge": "G1"})
               and ln.get("window") == {"start": "2024-01-01", "end": "2024-12-31"} for ln in lines))
        ok("the held-out line carries no `key`, so the study tool does not count the held-out data as opened",
           all("key" not in ln for ln in lines if ln.get("kind") == "held-out"))
        ok("a second start in the same directory is refused", "already started" in said(_start_typed, x, A(request=str(req))))
        ok("a second exploratory study cannot held out a window the first one explored",
           "cannot be held out" in said(_start_typed, Exploration(work / "explorations" / "E-AGAIN"),
                                         A(request=str(req), held_out_window="2024-06-01:2024-12-31", working_window="2023-01-01:2023-12-31")))
        ok("the request is bound by checksum", x.started()["data"]["request"]["sha"] == sf.sha_file(req))

        # ---- knowledge before looking --------------------------------------------------------------
        s1 = script(x, "pairs.py", "import json, sys\nd = json.load(open(sys.argv[1]))\nprint('rows', len(d['rows']))\n")
        ok("the first analysis is refused until the knowledge has been listed", "run `known` first" in analysis(x, ["{python}", s1, str(data)]))
        quiet(cmd_known, x, A(bundle=[str(bundle)], question=None))
        listed = last(x.events(), "knowledge.listed")["data"]["concepts"]
        ok("`known` logs the concepts that bear on the question, each with who signed it",
           len(listed) == 1 and listed[0]["signed"] and listed[0]["signed_by"] == ["human:toy-responsible-scientist"])
        quiet(cmd_read, x, A(concept=str(bundle / "gotchas" / "follow-datum.md"), takes="score changes, not levels"))
        ok("`read` records what was read, by checksum", last(x.events(), "knowledge.read")["data"]["sha256"] == sf.sha_file(bundle / "gotchas" / "follow-datum.md"))
        ok("`known` records each base it read with its commit, and `read` the base the page came from",
           [b["name"] for b in last(x.events(), "knowledge.listed")["data"]["bases"]] == [bundle.name]
           and "commit" in last(x.events(), "knowledge.listed")["data"]["bases"][0] and last(x.events(), "knowledge.read")["data"]["base"] == bundle.name)

        # ---- analyses: logged, and the sandbox ------------------------------------------------------------
        ok("an analysis on working data runs, though the file's retrieval date falls in the unblind held-out window (only the declared time keys are data)",
           analysis(x, ["{python}", s1, str(data)]) == "")
        e = last(x.events(), "analysis.run")
        ok("the analysis is logged with the data by checksum", e["data"]["inputs"] and any(i["sha256"] == sf.sha_file(data) for i in e["data"]["inputs"]))
        ok("the analysis is logged with its script by checksum and what came out",
           e["data"]["script_sha"] == sf.sha_file(x.d / s1) and "rows 12" in e["data"]["out_head"])
        ok("a logged analysis reproduces when it is run again, and the recheck adds nothing to the log",
           (lambda n: said(cmd_recheck, x, A(analysis="A-001")) == "" and len(x.events()) == n)(len(x.events())))
        ok("an analysis writes an output record that says exploring", json.loads((x.d / "output-records/A-001.json").read_text())["way"] == WAY)
        ok("an analysis without a reason is refused", "what this analysis is trying" in analysis(x, ["{python}", s1, str(data)], why=""))
        ok("an analysis through a shell is refused", "not a launcher" in analysis(x, ["bash", "-c", "cat x"]))
        ok("an analysis through `python -c` is refused", "followed directly by the script" in analysis(x, ["{python}", "-c", "print(1)"]))
        before = len(x.events())
        ok("an analysis that names data inside the held-out window is refused", "held out" in analysis(x, ["{python}", s1, str(later)]))
        ok("the refusal is logged", len(x.events()) == before + 1 and x.events()[-1]["kind"] == "analysis.refused")
        ok("an analysis that names a data file whose declared window overlaps the held-out window is refused",
           "its window" in analysis(x, ["{python}", s1, str(declared)]))
        ok("an analysis that passes a date inside the held-out window is refused",
           "date inside the held-out window" in analysis(x, ["{python}", s1, str(data), "--start", "2025-05-01"]))
        ok("an analysis that names the held-out path is refused", "held-out path" in analysis(x, ["{python}", s1, str(early)]))
        odd = tmp / "odd_keys.json"
        odd.write_text(json.dumps({"retrieved": "2026-09-08", "rows": [{"when": "2025-06-01T00:00:00Z", "a": 1.0}]}))
        ok("a data file that keeps its times under a key nobody declared is still refused when they sit in its rows",
           "inside the held-out window" in analysis(x, ["{python}", s1, str(odd)]))
        link = x.d / "analyses" / "innocent.json"
        link.symlink_to(later)
        ok("a link with an innocent name that points at held-out data is refused", "held out" in analysis(x, ["{python}", s1, "analyses/innocent.json"]))
        link.unlink()
        ok("an analysis cannot run the study tool, this tool or the knowledge tool",
           "not an analysis" in analysis(x, ["{python}", str(HERE / "sf.py"), "record-registration", "--study", "s", "--by", "human:someone"])
           and "not an analysis" in analysis(x, ["uv", "run", str(HERE / "explore.py"), "review", "--exploration", str(x.d), "--by", "agent:other", "--verdict", "no-holes-found", "--file", "x"]))
        ok("another exploratory study of the same subject cannot explore what this one held out",
           "another does not explore" in said(_start_typed, Exploration(work / "explorations" / "E-REACH"),
                                              A(request=str(req), held_out_window="2027-01-01:2027-12-31", working_window="2025-05-01:2025-12-31")))
        xo = fresh("E-OTHER", held_out_window="2027-01-01:2027-12-31", working_window="2023-01-01:2023-12-31")
        known(xo)
        so = script(xo, "p.py", "print('ok')\n")
        ok("an exploratory study is also sandboxed from what another exploratory study held out for the same subject",
           xo.held_out()["also_held_out"] and "held out" in analysis(xo, ["{python}", so, str(later)]))
        s2 = script(x, "fetch_later.py", "START = '2025-05-01'\nprint('would fetch from', START)\n")
        ok("an analysis whose script names a date inside the held-out window is refused", "date inside" in analysis(x, ["{python}", s2]))
        s3 = script(x, "sneak.py", "import json\njson.dump({'rows': [{'time': '20' + '25-07-01T00:00:00Z', 'a': 1}]}, open('got.json', 'w'))\n")
        ok("an analysis that leaves held-out data in the exploratory study spoils it", "spoiled" in analysis(x, ["{python}", s3]))
        ok("the breach is logged", last(x.events(), "held-out.reached") is not None)
        ok("a spoiled exploratory study takes no more analyses", "spoiled" in analysis(x, ["{python}", s1, str(data)]))
        ok("a spoiled exploratory study cannot record a preliminary result", "spoiled" in said(cmd_preliminary_result, x, A(file=str(req))))
        ok("a spoiled exploratory study cannot end as a preliminary result", "spoiled" in said(cmd_end, x, A(outcome="preliminary-result", summary="x")))
        quiet(cmd_end, x, A(outcome="stop", summary="held-out data reached the exploratory study"))
        ok("a spoiled exploratory study can end as a stop, and nothing is handed over from it",
           "nothing is handed over" in said(cmd_hand_over, x, A(by="agent:tester-coordinating", study_id="STUDY-T")))
        ok("check-log names the breach", any("reached the exploratory study" in q for q in check_log(x)))

        # ---- sites and releases ----------------------------------------------------------------------
        xs = fresh("E-SITES", how="sites never unblinded", held_out_window=None, held_out_sites="G7,G8", working_window=None,
                   subject="reach_id=R2,gauge=G2")
        known(xs)
        ss = script(xs, "p.py", "print('ok')\n")
        site_file = tmp / "sites.json"
        site_file.write_text(json.dumps({"gauge": "g7", "rows": []}))
        ok("an analysis that names a held-out site is refused", "held out" in analysis(xs, ["{python}", ss, "--gauge", "G7"]))
        ok("an analysis on a data file that holds a held-out site is refused", "held out" in analysis(xs, ["{python}", ss, str(site_file)]))
        ok("a new release held out without a cut-off is refused: a release that arrives as rows of the same file carries no mark, and a "
           "proposal whose STAC description cannot fix the cut-off (no Item outside the release, and no `after`) is not made",
           "the metadata cannot fix it" in said(_start_typed, Exploration(work / "explorations" / "E-REL-0"), A(
               request=str(req), id="E-REL-0", how="a new release", held_out_window=None, held_out_release=["PRODUCT_v3"], working_window=None,
               subject="reach_id=R3,gauge=G3", working_data=[str(data)])) and not (work / "explorations" / "E-REL-0").exists())
        xr = fresh("E-REL", how="a new release", held_out_window=None, held_out_release=["PRODUCT_v3"], working_window=None,
                   subject="reach_id=R3,gauge=G3", release_cut_off="2024-12-31")
        known(xr)
        sr = script(xr, "p.py", "print('ok')\n")
        ok("an analysis that names a held-out release is refused", "held out" in analysis(xr, ["{python}", sr, "--collection", "product_V3"]))
        ok("an analysis that names another release runs", analysis(xr, ["{python}", sr, "--collection", "PRODUCT_v2"]) == "")
        # the release binds the data as it stands (found by the first real run: the next monthly update would have come in as
        # plain dated rows of the same file, and any analysis could have read them)
        ok("a month written as a year and a month is read against the cut-off, and a range of years is not a month",
           past_cut_off("A,2024-12,1.0\nA,2025-01,1.1\n1970-2010 2025-02-03", "2024-12-31") == ["2025-01", "2025-02-03"]
           and past_cut_off("A,2024-12,1.0 in 1970-2010", "2024-12-31") == [])
        monthly = tmp / "monthly"
        monthly.mkdir()
        rows = "Source,Year,Mean\n" + "".join(f"A,2024-{m:02d},{m / 10}\n" for m in range(1, 13))
        (monthly / "monthly.csv").write_text(rows)
        rel = dict(how="a new release", held_out_window=None, held_out_release=["next-update"], working_window=None, subject="reach_id=R70,gauge=G70")
        ok("a release whose cut-off is before what the working data holds is refused at the start: the data already goes past it",
           "already holds dates past the cut-off" in said(_start_typed, Exploration(work / "explorations" / "E-CUT-0"), A(
               request=str(req), id="E-CUT-0", working_data=[str(monthly)], release_cut_off="2024-06-30", **rel)))
        ok("and so is a working window that runs past the cut-off",
           "past the cut-off" in said(_start_typed, Exploration(work / "explorations" / "E-CUT-0"), A(
               request=str(req), id="E-CUT-0", working_data=[str(monthly)], release_cut_off="2024-12-31", **{**rel, "working_window": "2024-01-01:2025-06-30"})))
        xc = fresh("E-CUT", working_data=[str(monthly)], release_cut_off="2024-12-31", **rel)
        known(xc)
        sc = script(xc, "tail.py", "import sys\nprint(open(sys.argv[1]).read().splitlines()[-1])\n")
        ok("the start binds every working file by checksum and records the cut-off",
           xc.held_out()["cut_off"] == "2024-12-31" and [b["sha256"] for b in xc.held_out()["bound"]] == [sf.sha_file(monthly / "monthly.csv")])
        ok("an analysis over the working data as it stood runs", analysis(xc, ["{python}", sc, str(monthly / "monthly.csv")]) == "")
        (monthly / "monthly.csv").write_text(rows + "A,2025-01,9.9\nA,2025-02,9.8\n")  # the source publishes; the file is refreshed in place
        before = len(xc.events())
        got = analysis(xc, ["{python}", sc, str(monthly / "monthly.csv")])
        ok("an analysis over a working file refreshed with months past the cut-off is refused, and the refusal is logged, not a breach",
           "has changed since the exploratory study started" in got and "2025-01" in got and len(xc.events()) == before + 1
           and xc.events()[-1]["kind"] == "analysis.refused" and not breached(xc.events()))
        ok("a recheck over the refreshed file runs nothing", "nothing is run" in said(cmd_recheck, xc, A(analysis="A-001")))
        (xc.d / "analyses" / "copy.csv").write_text((monthly / "monthly.csv").read_text())
        ok("a copy of the refreshed file put in the exploratory study is refused too: it holds months past the cut-off",
           "holds a date past the cut-off" in analysis(xc, ["{python}", sc, "analyses/copy.csv"]))
        # A4-07: copies of the release in the forms the fourth attack used, and in more: each is read row by row and refused
        e25 = int(dt.datetime(2025, 1, 15, tzinfo=dt.timezone.utc).timestamp())
        forms = {"split.csv": "year,month,value\n2024,12,0.1\n2025,1,0.9\n", "decimal.csv": "time,value\n2024.9583,0.1\n2025.0417,0.9\n",
                 "named.csv": "when,value\nDec 2024,0.1\nJan 2025,0.9\n", "doy.csv": "date,value\n2024-366,0.1\n2025-015,0.9\n",
                 "epoch.csv": f"epoch,value\n{e25 - 40 * 86400},0.1\n{e25},0.9\n", "rows.json": json.dumps([{"epoch": e25 - 40 * 86400, "v": 0.1}, {"epoch": e25, "v": 0.9}]),
                 "week.csv": "period,value\n2024-W51,0.1\n2025-W03,0.9\n", "compact.csv": "day,value\n20241215,0.1\n20250115,0.9\n",
                 "dmy.csv": "date,value\n15/12/2024,0.1\n15/01/2025,0.9\n", "mdy.csv": "date,value\n12/15/2024,0.1\n01/15/2025,0.9\n",
                 "yyyymm.csv": "yyyymm,value\n202412,0.1\n202501,0.9\n", "named-day.csv": "date,value\n15 December 2024,0.1\nJanuary 15 2025,0.9\n",
                 "zone.csv": "timestamp,value\n2024-12-31T12:00:00Z,0.1\n2024-12-31T23:30:00-05:00,0.9\n",
                 "doy-columns.csv": "year,doy,value\n2024,300,0.1\n2025,15,0.9\n", "nested.json": json.dumps({"series": {"rows": [{"date": "2024-12"}, {"date": "2025-01"}]}}),
                 "keyed.json": json.dumps({"2024-12": {"v": 0.1}, "2025-01": {"v": 0.9}}), "lists.json": json.dumps([["2024-12", 0.1], ["Jan 2025", 0.9]])}
        let_through = []
        for name, body in forms.items():
            (xc.d / "analyses" / name).write_text(body)
            if "holds a date past the cut-off" not in analysis(xc, ["{python}", sc, f"analyses/{name}"]):
                let_through.append(name)
        ok("A4-07: a copy of the release given to an analysis is refused in every form the fourth attack used (year and month in two columns, a "
           "decimal year, a month by its name, a day of the year, seconds since 1970 in a CSV and in JSON under a key not listed as a time) "
           "and in more (an ISO week, eight digits, day first and month first, six digits, a named day, a timestamp after the cut-off in "
           "UTC, a year and a day-of-year column, rows nested in JSON, rows kept under their dates, rows as lists)"
           + (f" (let through: {let_through})" if let_through else ""), not let_through)
        (xc.d / "analyses" / "undated.csv").write_text("date,value\n2024-11,0.1\nsometime,0.2\n")
        ok("A4-07: under a release held out, dated data with a row the tool cannot date is refused: that row may be a row of the release",
           "whose date the tool cannot read" in analysis(xc, ["{python}", sc, "analyses/undated.csv"]))
        before_forms = {"split.csv": "year,month,value\n2024,11,0.1\n2024,12,0.9\n", "zone.csv": "timestamp,value\n2024-12-31T23:30:00Z,0.9\n",
                        "named.csv": "when,value\nNov 2024,0.1\nDec 2024,0.9\n", "plain.csv": "site,lat,lon\nG70,30.1,-91.2\n"}
        ran_before = []
        for name, body in before_forms.items():
            (xc.d / "analyses" / f"ok-{name}").write_text(body)
            ran_before.append(analysis(xc, ["{python}", sc, f"analyses/ok-{name}"]) == "")
        ok("the same forms holding only dates on or before the cut-off are given to an analysis, and so is a table with no dates at all",
           all(ran_before))
        placed = [{"role": "script", "from": "analyses/tail.py", "at": "tail.py", "sha256": "0"}, {"role": "input", "from": "analyses/split.csv", "at": "split.csv"}]
        ok("A4-07: a promoted method leaves out every run whose inputs were not the working data as it stood (here, a copy of the release's "
           "months), so its cases never hold held-out data", "dates past the cut-off" in str(not_working_data(xc, xc.held_out(), placed))
           and not_working_data(xc, xc.held_out(), [placed[0], {"role": "input", "from": "analyses/ok-split.csv", "at": "s.csv"}]) is None)
        (monthly / "monthly.csv").write_text(rows)
        (monthly / "extra.csv").write_text("Source,Year,Mean\nA,2024-12,1.0\n")
        ok("a file that was not in the working data at the start is refused, whatever its dates",
           "was not in the working data when the exploratory study started" in analysis(xc, ["{python}", sc, str(monthly / "extra.csv")]))
        (monthly / "extra.csv").unlink()
        ok("another exploratory study of the same subject cannot explore past the cut-off of the release held out",
           "another does not explore" in said(_start_typed, Exploration(work / "explorations" / "E-CUT-2"), A(
               request=str(req), id="E-CUT-2", **{**rel, "held_out_release": ["a-later-update"], "working_window": "2024-01-01:2025-06-30"},
               release_cut_off="2025-06-30", working_data=[str(monthly)])))
        (monthly / "monthly.csv").write_text(rows + "A,2025-01,9.9\n")  # the release arrives in place
        no_window = said(_start_typed, Exploration(work / "explorations" / "E-CUT-3"), A(
            request=str(req), id="E-CUT-3", how="sites never unblinded", held_out_window=None, held_out_sites="NOWHERE-1", working_window=None,
            subject="reach_id=R70,gauge=G70", why="a site nobody uses", working_data=[str(monthly)]))
        other_name = said(_start_typed, Exploration(work / "explorations" / "E-CUT-4"), A(
            request=str(req), id="E-CUT-4", how="sites never unblinded", held_out_window=None, held_out_sites="NOWHERE-1", working_window=None,
            subject="record=the-same-file-by-another-name", why="a site nobody uses", working_data=[str(monthly)]))
        elsewhere = said(_start_typed, Exploration(work / "explorations" / "E-CUT-5"), A(
            request=str(req), id="E-CUT-5", how="sites never unblinded", held_out_window=None, held_out_sites="NOWHERE-1", working_window="2020-01-01:2025-12-31",
            subject="reach_id=R70,gauge=G70", why="a site nobody uses", working_data=[str(monthly)], studies=str(tmp / "other-studies")))
        (monthly / "monthly.csv").write_text(rows)
        ok("A4-09: another exploratory study of the data whose release is held out cannot explore past the cut-off: with no working window, under "
           "another name for the subject, and with a record of its own choosing, each start is refused and nothing is started",
           "another does not explore, with or without a working window" in no_window and "another does not explore, with or without a working window" in other_name
           and "names a record other than the workspace's own" in elsewhere
           and not any((work / "explorations" / n).exists() for n in ("E-CUT-3", "E-CUT-4", "E-CUT-5")) and not (tmp / "other-studies").exists())
        explored = [ln for ln in record_lines(work / "studies" / "unblindings.jsonl") if ln.get("kind") == "explored" and ln.get("study") == "E-CUT"]
        ok("A4-14: an exploratory study that hold a release out, with no working window, is on the record as having explored the data up to the "
           "cut-off, and not the release after it", explored and explored[-1]["window"] == {"start": "0001-01-01", "end": "2024-12-31"})
        rmeta = stac_tool().as_stac(tmp / "fd-release", {"subject": {"reach_id": "R71", "gauge": "G71"},
                                                         "items": [{"id": "A-2024", "series": "A", "start": "2024-01-01", "end": "2024-12-31", "count": 12}],
                                                         "releases": [{"name": "next-update", "cadence": "monthly"}]},
                                    assets={"A-2024": [monthly / "monthly.csv"]})
        rp_ = tmp / "proposals" / "release.yaml"
        quiet(fdt.cmd_propose, fdt.A(metadata=str(rmeta), kind="next-release", release="next-update", what="w", why="y", unfair="u",
                                     studies=str(fwork / "studies"), out=str(rp_)))
        rstart = dict(request=str(req), how="a new release", held_out_window=None, held_out_release=["next-update"], working_window=None,
                      subject="reach_id=R71,gauge=G71", held_out_data=str(rp_), studies=str(fwork / "studies"))
        typed_ = io.StringIO()
        with contextlib.redirect_stderr(typed_):
            try:
                build_parser().parse_args(["start", "--exploration", str(fwork / "explorations" / "E-RP-0"), "--by", "agent:x", "--id", "E-RP-0", "--question", "q?",
                                           "--request", str(req), "--held-out-data", str(rp_), "--release-cut-off", "2024-11-30"])
                typed_code = None
            except SystemExit as gone:
                typed_code = gone.code
        ok("a proposal of the next release fixes the cut-off from the metadata, and a start with another cut-off is refused: the start has "
           "no option for one", fdt.load(rp_)["rule"]["cut_off"] == "2024-12-31" and typed_code == 2 and "unrecognized arguments" in typed_.getvalue()
           and not (fwork / "explorations" / "E-RP-0").exists())
        other = tmp / "other-monthly"
        other.mkdir()
        (other / "monthly.csv").write_text(rows.replace("A,2024-03,0.3", "A,2024-03,0.4"))
        ok("a start whose working file is not the file the metadata described, by checksum, is refused",
           "not the file the metadata describes" in said(_start_typed, Exploration(fwork / "explorations" / "E-RP-0"), A(id="E-RP-0", working_data=[str(other)], **rstart)))
        xrp = Exploration(fwork / "explorations" / "E-RP")
        quiet(_start_typed, xrp, A(id="E-RP", working_data=[str(monthly)], **rstart))
        ok("with the proposal, the start takes the cut-off it fixed and binds the file the metadata described",
           xrp.held_out()["cut_off"] == "2024-12-31" and xrp.held_out()["bound"][0]["sha256"] == sf.sha_file(monthly / "monthly.csv"))
        # ---- Parquet working data, read by its dates; DuckDB inside an analysis; the Items of a STAC description bound by checksum ----
        st_ = stac_tool()
        pqdir = tmp / "parquet"
        pqdir.mkdir()

        def pq(name: str, sql: str, where: Path = pqdir) -> Path:
            con = st_.duck([where])
            con.execute(f"COPY ({sql}) TO {st_.sql_text(str(where / name))} (FORMAT parquet)")
            con.close()
            return where / name
        pq("good.parquet", "SELECT DATE '2024-01-01' + i::INTEGER AS day, 'R1' AS reach, i * 0.5 AS v FROM range(300) t(i)")
        xq = fresh("E-PARQUET", working_data=[str(pqdir)])
        known(xq)
        sq = script(xq, "duck.py", "import duckdb, os, sys\ncon = duckdb.connect()\n"
                    "print('rows', con.execute(f\"select count(*) from read_parquet('{os.path.abspath(sys.argv[1])}')\").fetchone()[0])\n"
                    "for name, q in (('remote', \"select * from read_parquet('https://example.invalid/x.parquet')\"), ('install', 'INSTALL httpfs'),\n"
                    "                ('load', 'LOAD httpfs'), ('unlock', 'SET enable_external_access = true'), ('autoload', 'SET autoload_known_extensions = true')):\n"
                    "    try:\n        con.execute(q)\n        print(name, 'RAN')\n    except Exception:\n        print(name, 'refused')\n"
                    "for name, f in (('default', lambda: duckdb.sql(\"select * from read_csv('https://example.invalid/y.csv')\")),\n"
                    "                ('inner', lambda: __import__('_duckdb').connect().execute('INSTALL httpfs'))):\n"
                    "    try:\n        f()\n        print(name, 'RAN')\n    except Exception:\n        print(name, 'refused')\n")
        before = len(xq.events())
        got = analysis(xq, ["{python}", sq, str(pqdir / "good.parquet")])
        rq = json.loads((xq.d / "output-records" / f"{xq.events()[-1]['data']['id']}.json").read_text()) if xq.events()[-1]["kind"] == "analysis.run" else {}
        outq = (xq.d / rq["output"]["file"]).read_text() if rq else ""
        ok("an analysis is given Parquet working data once the sandbox has read its date column, every row, and the output record says what it read",
           got == "" and "rows 300" in outq and rq["ran_in"]["parquet_read_by_the_sandbox"][str(pqdir / "good.parquet")]["rows"] == 300
           and rq["ran_in"]["parquet_read_by_the_sandbox"][str(pqdir / "good.parquet")]["last"] == "2024-10-26"
           and rq["ran_in"]["parquet_read_by_the_sandbox"][str(pqdir / "good.parquet")]["sha256"] == sf.sha_file(pqdir / "good.parquet"))
        ok("DuckDB inside an analysis cannot read a remote file, install or load an extension, or turn its settings back on, on a connection it "
           "makes, on the default one or on the inner module's",
           all(f"{n} refused" in outq for n in ("remote", "install", "load", "unlock", "autoload", "default", "inner")) and "RAN" not in outq)
        pq("inwin.parquet", "SELECT DATE '2025-04-01' + i::INTEGER AS day, i AS v FROM range(60) t(i)")
        got = analysis(xq, ["{python}", sq, str(pqdir / "inwin.parquet")])
        ok("a Parquet file with rows inside the held-out window is refused, the row-group statistics first, and the refusal is logged",
           "dated inside the held-out window" in got and "row-group statistics" in got and xq.events()[-1]["kind"] == "analysis.refused")
        pq("nodate.parquet", "SELECT i AS n, i * 0.5 AS v FROM range(10) t(i)")
        pq("holes.parquet", "SELECT CASE WHEN i = 3 THEN NULL ELSE DATE '2024-02-01' + i::INTEGER END AS day, i AS v FROM range(10) t(i)")
        ok("a Parquet file with no date column, or with a row whose date cannot be read, is refused",
           "no date column" in analysis(xq, ["{python}", sq, str(pqdir / "nodate.parquet")])
           and "1 row(s) whose date the sandbox cannot read" in analysis(xq, ["{python}", sq, str(pqdir / "holes.parquet")]))
        (pqdir / "fake.parquet").write_text("day,v\n2024-01-01,1\n")
        ok("a file named like Parquet that is not Parquet is refused", "is not one" in analysis(xq, ["{python}", sq, str(pqdir / "fake.parquet")]))
        reldir = tmp / "parquet-release"
        reldir.mkdir()
        pq("upto.parquet", "SELECT DATE '2024-01-01' + i::INTEGER AS day, i AS v FROM range(366) t(i)", reldir)
        xqr = fresh("E-PARQUET-REL", how="a new release", held_out_window=None, held_out_release=["next-parquet"], working_window=None,
                    subject="reach_id=R71,gauge=G71", release_cut_off="2024-12-31", working_data=[str(reldir)])
        known(xqr)
        sq2 = script(xqr, "n.py", "import sys\nprint('given', len(sys.argv) - 1)\n")
        ok("under a release, Parquet working data up to the cut-off is read in full and runs; its checksum is bound at the start",
           analysis(xqr, ["{python}", sq2, str(reldir / "upto.parquet")]) == ""
           and [b["sha256"] for b in xqr.held_out()["bound"]] == [sf.sha_file(reldir / "upto.parquet")])
        pq("upto.parquet", "SELECT DATE '2024-01-01' + i::INTEGER AS day, i AS v FROM range(400) t(i)", reldir)
        got = analysis(xqr, ["{python}", sq2, str(reldir / "upto.parquet")])
        ok("a Parquet working file refreshed with rows past the cut-off is refused: its checksum changed and its dates say so",
           "has changed since the exploratory study started" in got and "holds a date past the cut-off" in got and xqr.events()[-1]["kind"] == "analysis.refused")
        stdir = tmp / "stac-data"
        (stdir / "working").mkdir(parents=True)
        (stdir / "later").mkdir()
        w24, l25 = stdir / "working" / "first.csv", stdir / "later" / "second.csv"
        w24.write_text("time,a,b\n" + "".join(f"2024-{m:02d}-15,{m},{m * 1.1:.2f}\n" for m in range(1, 13)))
        l25.write_text("time,a,b\n" + "".join(f"2025-{m:02d}-15,{m},{m * 1.1:.2f}\n" for m in range(6, 13)))
        stcol = {"type": "Collection", "stac_version": st_.STAC_VERSION, "stac_extensions": [], "id": "a-b", "description": "A and B",
                 "license": "other", "extent": {"spatial": {"bbox": [list(st_.GLOBAL)]}, "temporal": {"interval": [["2024-01-15T00:00:00Z", None]]}},
                 "sf:subject": {"reach_id": "R1", "gauge": "G1"}}
        st_items = [st_.make_item(n, "a-b", d0, d1, f, stdir / "cat" / "items", None, "global", {"sf:count": c})
                    for n, d0, d1, f, c in (("first", dt.date(2024, 1, 15), dt.date(2024, 12, 15), w24, 12),
                                            ("second", dt.date(2025, 6, 15), dt.date(2025, 12, 15), l25, 7))]
        st_.write_description(stdir / "cat", stcol, st_items)
        sprop = tmp / "proposals" / "stac-later.yaml"
        quiet(fdt.cmd_propose, fdt.A(metadata=str(stdir / "cat" / "collection.json"), kind="later-period", from_="2025-04-28", what="w", why="y",
                                    unfair="u", studies=str(work / "studies"), out=str(sprop)))
        xst = fresh("E-STAC", working_data=[str(stdir / "working")], held_out_data=str(sprop))
        known(xst)
        sst = script(xst, "rows.py", "import sys\nprint('lines', len(open(sys.argv[1]).read().splitlines()))\n")
        ok("an exploratory study held out from a STAC description binds the Items by the checksums of their files, and an analysis at a working Item's "
           "file runs", xst.held_out()["stac"]["held_out_items"] == {sf.sha_file(l25): "second"}
           and xst.held_out()["stac"]["working"] == {sf.sha_file(w24): "first"} and analysis(xst, ["{python}", sst, str(w24)]) == "")
        (stdir / "working" / "extra.csv").write_text("time,a,b\n2024-03-01,1,1\n")
        ok("a file in the working data that is not the file of a working Item is refused: the sandbox checks what it lets an analysis read "
           "against the bound Items' checksums", "not, by its checksum, the file of any working Item" in analysis(xst, ["{python}", sst, str(stdir / "working" / "extra.csv")]))
        (xst.d / "analyses" / "renamed.txt").write_bytes(l25.read_bytes())
        ok("a copy of a held-out Item's file, under any name, is refused by its checksum",
           "the file of the held-out Item second" in analysis(xst, ["{python}", sst, "analyses/renamed.txt"]))
        (xst.d / "analyses" / "renamed.txt").unlink()
        (stdir / "working" / "extra.csv").unlink()
        shutil.copyfile(l25, stdir / "working" / "second-copy.csv")
        ok("a start whose working data holds a held-out Item's file is refused",
           "the file of the held-out Item" in said(_start_typed, Exploration(work / "explorations" / "E-STAC-2"),
                                                     A(request=str(req), id="E-STAC-2", working_data=[str(stdir / "working")], held_out_data=str(sprop))))
        (stdir / "working" / "second-copy.csv").unlink()
        # a site is written many ways: the sandbox reads the ways people type it (found by the hydrologist's review)
        xu = fresh("E-USGS", how="sites never unblinded", held_out_window=None, held_out_sites="USGS-06935965,USGS-06909000", working_window=None,
                   subject="reach_id=R9,gauge=USGS-07374000")
        known(xu)
        su = script(xu, "p.py", "print('ok')\n")
        ok("an analysis that names a held-out site with its agency in front is refused", "held out" in analysis(xu, ["{python}", su, "--gauge", "usgs-06935965"]))
        ok("an analysis that names a held-out site by its bare number, the way a fetch script takes it, is refused",
           "held out" in analysis(xu, ["{python}", su, "--gauge", "06935965"]))
        ok("an analysis that names it with the leading zero dropped is refused", "held out" in analysis(xu, ["{python}", su, "--gauge=6935965"]))
        sn = script(xu, "fetch_site.py", "SITE = '06909000'\nprint('would fetch', SITE)\n")
        ok("an analysis whose script names a held-out site by its bare number is refused", "held out" in analysis(xu, ["{python}", sn]))
        bare_file = tmp / "bare_site.json"
        bare_file.write_text(json.dumps({"site_no": "06935965", "rows": []}))
        ok("a data file that holds a held-out site as a bare number is refused", "held out" in analysis(xu, ["{python}", su, str(bare_file)]))
        bare_file.write_text(json.dumps({"site_no": 6935965, "rows": []}))
        ok("a data file that holds it as a number, zeros lost, is refused", "held out" in analysis(xu, ["{python}", su, str(bare_file)]))
        ok("a longer number that only contains a held-out site number is not that site, and the working site runs",
           analysis(xu, ["{python}", su, "--gauge", "07374000", "--n", "106935965"]) == "")
        ok("a study's plan may name a held-out site by its bare number", names_token('{"gauge": "06935965"}', "USGS-06935965", xu.held_out())
           and not names_token('{"gauge": "07374000"}', "USGS-06935965", xu.held_out()))
        xn = fresh("E-NOTHING", nothing_held_out="one record and all of it has been seen", held_out_window=None, working_window=None,
                   subject="reach_id=R4,gauge=G4")
        ok("an exploratory study with no held-out data says so and writes no held-out line",
           xn.held_out()["how"] == "nothing" and not any(ln.get("exploration") == "E-NOTHING" and ln.get("kind") == "held-out" for ln in record_lines(record)))

        # ---- choices, notes, the preliminary result ----------------------------------------------------------------
        y = fresh("E-2", subject="reach_id=R5,gauge=G5")
        known(y)
        sy = script(y, "pairs.py", "import json, sys\nd = json.load(open(sys.argv[1]))\nprint('rows', len(d['rows']))\n")
        sbad = script(y, "broken.py", "raise SystemExit(3)\n")
        analysis(y, ["{python}", sy, str(data)])
        analysis(y, ["{python}", sbad])
        analysis(y, ["{python}", sy, str(later)])
        ok("a choice without an alternative is refused", "alternative" in said(cmd_choice, y, A(choice="pair within 15 minutes", alternative=[], rests_on="x")))
        quiet(cmd_choice, y, A(choice="pair within 15 minutes", alternative=["60 minutes", "nearest reading"], rests_on="the gauge reports every 15 minutes", analysis="A-001"))
        quiet(cmd_choice, y, A(choice="drop passes flagged degraded", alternative=["keep all"], rests_on="one degraded pass at low stage", analysis="A-001"))
        judged(y, "CHOICE-002")
        ok("a choice is logged with its alternatives and what it rests on",
           last(y.events(), "choice.recorded")["data"]["alternatives"] == ["keep all"])
        quiet(cmd_note, y, A(kind="missing", about="the A product", text="the flag is not described", evidence="output-records/A-001.json"))
        ok("a note is a file and a log event, and says it comes from exploring",
           json.loads((y.d / "notes/NOTE-001.json").read_text())["way"] == WAY and last(y.events(), "note.raised")["data"]["text"])
        # A7-06: a note's evidence was read from anywhere: `..`, an absolute path, a link out of the folder
        (y.d.parent / "outside-a7-06.json").write_text("{}\n")
        (y.d / "output-records" / "link-a7-06.json").symlink_to(y.d.parent / "outside-a7-06.json")
        (y.d / "linked-a7-06").symlink_to(y.d.parent, target_is_directory=True)
        notes_before = sum(1 for e in y.events() if e["kind"] == "note.raised")
        why_06 = [said(cmd_note, y, A(kind="missing", about="x", text="y", evidence=ev_)) for ev_ in
                  ("../outside-a7-06.json", str(y.d.parent / "outside-a7-06.json"), "output-records/link-a7-06.json",
                   "linked-a7-06/outside-a7-06.json", "output-records/../../outside-a7-06.json")]
        ok("A7-06: a note's evidence outside the exploratory study's own folder (by `..`, an absolute path, a link to a file or a folder) is "
           "refused, and no note is recorded", all("own folder" in w for w in why_06)
           and sum(1 for e in y.events() if e["kind"] == "note.raised") == notes_before)
        (y.d / "output-records" / "link-a7-06.json").unlink()
        (y.d / "linked-a7-06").unlink()
        preliminary_result = {"estimate": {"none": "the analyses count rows and give no estimate with an interval"}, "summary": {"seems_true": "The second record seems to track the first in twelve months.", "how_strong": "One analysis on one year of working data.",
                            "cannot_settle": "Whether it holds in another year or at another site."}, "what_seems_true": "A follows B closely over the year, on changes.", "how_it_was_found": "By pairing the two records and scoring changes.",
                "evidence": ["A-001"], "choices_that_would_change_it": [{"choice": "CHOICE-002", "how": "keeping all moves the gain"}],
                "choices_that_would_not": [], "pitfalls": ["levels are on different datums"],
                "proposed_plan": {"question": "Is the gain of A on B within five percent of one?", "quantity_estimated": "the gain",
                                  "difference_that_matters": "five percent", "rule_sketch": "interval inside 0.95 to 1.05"}}
        lf = y.d / "preliminary-result.yaml"
        lf.write_text(yaml.safe_dump(preliminary_result))
        ok("a preliminary result that leaves a recorded choice unplaced is refused", "does not say whether it would change" in said(cmd_preliminary_result, y, A(file=str(lf))))
        preliminary_result["choices_that_would_not"] = [{"choice": "CHOICE-001", "why": "60 minutes gives the same pairs"}]
        preliminary_result["evidence"] = ["A-002"]
        lf.write_text(yaml.safe_dump(preliminary_result))
        ok("a preliminary result that rests on a failed analysis is refused", "which failed" in said(cmd_preliminary_result, y, A(file=str(lf))))
        preliminary_result["evidence"] = ["A-009"]
        lf.write_text(yaml.safe_dump(preliminary_result))
        ok("a preliminary result that rests on an analysis that is not in the log is refused", "not in the log" in said(cmd_preliminary_result, y, A(file=str(lf))))
        preliminary_result["evidence"] = ["A-001"]
        lf.write_text(yaml.safe_dump({k: v for k, v in preliminary_result.items() if k != "proposed_plan"}))
        ok("a preliminary result without a proposed plan is refused", "proposed_plan" in said(cmd_preliminary_result, y, A(file=str(lf))))
        preliminary_result["what_seems_true"] = "A follows B closely over the year, with a gain of 1.0123 on changes."
        lf.write_text(yaml.safe_dump(preliminary_result))
        ok("a preliminary result that quotes a number no cited analysis printed is refused", "1.0123" in said(cmd_preliminary_result, y, A(file=str(lf))))
        preliminary_result["what_seems_true"] = "A follows B closely over the year, on changes, across 12 rows."
        lf.write_text(yaml.safe_dump(preliminary_result))
        ok("ending as a preliminary result before a preliminary result is recorded is refused", "no preliminary result" in said(cmd_end, y, A(outcome="preliminary-result", summary="x")))
        ok("a review before there is anything to review is refused", "nothing to review" in said(cmd_review, y, RA(y, by="agent:tester-review", verdict="holes-found", file=str(req))))
        quiet(cmd_preliminary_result, y, A(file=str(lf)))
        got = json.loads((y.d / "preliminary-result.json").read_text())
        ok("the preliminary result counts what was tried from the log, not from the preliminary result file",
           got["tried"] == {"analyses": 2, "failed": 1, "refused": 1, "ids": ["A-001", "A-002"], "comparisons_declared": 0})
        ok("the preliminary result says it is exploring and is not a finding", got["way"] == WAY and "not a finding" in got["status"]
           and "not a finding" in (y.d / "preliminary-result.md").read_text() and "cannot be signed" in (y.d / "preliminary-result.md").read_text())
        ok("the preliminary result carries the knowledge that was read and what was held out", got["held_out"]["window"]["start"] == "2025-04-28" and len(got["knowledge_read"]) == 1)
        ok("there is no command that signs, registrations or attaches a finding",
           not {"sign-off", "sign", "registration", "attach", "unblind"} & set(build_parser()._subparsers._group_actions[0].choices))

        # ---- review, end, hand-over ------------------------------------------------------------------
        ok("the hand-over is refused before the exploratory study has ended as a preliminary result",
           "has not ended as a preliminary result" in said(cmd_hand_over, y, A(by="agent:tester-coordinating", study_id="STUDY-T")))
        vf = tmp / "verdict.md"
        vf.write_text("# Review (exploring)\n\nHoles: the gain rests on one year.\n\n```points\n- major: the gain rests on one year only\n```\n")
        nvf = tmp / "verdict-no-holes.md"  # from factory version 0.46.0 a review lists its points; this one raises none
        nvf.write_text("# Review (exploring)\n\nNo holes: the gain holds on every check I ran.\n\n```points\nnone\n```\n")
        ok("the agent that explored cannot review its own preliminary result", "did part of this exploratory study" in said(cmd_review, y, RA(y, verdict="holes-found", file=str(vf))))
        ok("the same agent under another case of its name cannot either",
           "did part of this exploratory study" in said(cmd_review, y, RA(y, by="agent:TESTER-analysis", verdict="holes-found", file=str(vf))))
        ok("a verdict outside the two is refused", "one of" in said(cmd_review, y, RA(y, by="agent:tester-review", verdict="approve", file=str(vf))))
        quiet(cmd_review, y, RA(y, by="agent:tester-review", verdict="holes-found", file=str(vf)))
        ok("status after a review that found holes changing the conclusion sends the preliminary result back to be revised or ended, not to the "
           "decision (factory version 0.46.0; before it, the decision)", stage_of(y)["stage"] == "revise-or-end" and stage_of(y)["who"] == "analyst")
        quiet(cmd_preliminary_result, y, A(file=str(lf)))
        ok("a revised preliminary result is a new version, and the first is kept", (y.d / "preliminary-results/preliminary-result-v1.json").is_file() and json.loads((y.d / "preliminary-result.json").read_text())["version"] == 2)
        ok("ending as a preliminary result is refused until the latest preliminary result has been reviewed",
           "has not been reviewed" in said(cmd_end, y, A(outcome="preliminary-result", summary="A follows B on changes; worth a test")))
        ok("status names the review agent when the latest preliminary result is not reviewed", stage_of(y)["who"] == "review agent")
        ok("a note is not resolved while the preliminary result can still be revised: the curating agent waits for the end",
           "has not ended" in said(cmd_resolve, y, A(by="agent:tester-curating", note="NOTE-001", disposition="drafted", ref="knowledge-queue/gotchas/a-flag.md")))
        quiet(cmd_review, y, RA(y, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        ok("ending as a preliminary result is refused until a person has said the reviewed preliminary result is worth testing",
           "worth testing" in said(cmd_end, y, A(outcome="preliminary-result", summary="A follows B on changes; worth a test")))
        decision(y)
        quiet(cmd_end, y, A(outcome="preliminary-result", summary="A follows B on changes; worth a test"))
        ok("after the end nothing more is looked at", "has ended" in analysis(y, ["{python}", sy, str(data)]))
        ok("the agent that explored cannot make the hand-over", "did the exploring" in said(cmd_hand_over, y, A(study_id="STUDY-T")))
        ok("the hand-over refuses the exploratory study's own name for the study", "study-id" in said(cmd_hand_over, y, A(by="agent:tester-coordinating", study_id="E-2")))
        ok("a hand-over on a decision that was typed (practice) is refused unless it says practice too",
           "--local-practice" in said(cmd_hand_over, y, A(by="agent:tester-coordinating", study_id="STUDY-T")))
        quiet(cmd_hand_over, y, A(by="agent:tester-coordinating", study_id="STUDY-T", local_practice=True))
        ho = json.loads((y.d / "hand-over/hand-over.json").read_text())
        ok("the hand-over holds what `sf.py start` needs: an id, a question, a request by checksum",
           ho["study_id"] == "STUDY-T" and ho["question"].endswith("?") and ho["request"]["sha256"] == sf.sha_file(y.d / "hand-over/request.md"))
        ok("the handed-over request says where it came from and that the preliminary result is not a finding",
           "exploring, not a finding" in (y.d / "hand-over/request.md").read_text())
        ok("the handed-over request names who reviewed and who explored, and says names are typed",
           "agent:tester-review" in (y.d / "hand-over/request.md").read_text() and "agent:tester-analysis" in (y.d / "hand-over/request.md").read_text()
           and "typed, not proven" in (y.d / "hand-over/request.md").read_text())
        ok("nothing is handed over from an exploratory study that hold nothing out",
           "nothing was held out" in said(cmd_hand_over, xn, A(by="agent:tester-coordinating", study_id="STUDY-N")))

        # ---- the confirmatory study keeps the hold-out ----------------------------------------------------
        study = sf.Study(work / "studies" / "STUDY-T")
        quiet(sf.cmd_start, study, argparse.Namespace(id="STUDY-T", question=ho["question"], by="agent:tester-coordinating",
                                                      request=str(y.d / "hand-over/request.md"), asked_by=None))
        ok("the study tool starts a study from the hand-over", study.events()[0]["data"]["request"]["sha"] == ho["request"]["sha256"])
        whole = sf.study_contribution(study, sf.FACTORY)
        ok("a study started from a hand-over knows the exploratory study it came from, and its contribution statement reads both logs",
           study.events()[0]["data"]["from_exploration"]["id"] == y.started()["data"]["id"] and len(whole["logs"]) == 2
           and any(w["actor"].startswith("agent:tester-analysis") for r in whole["rows"] if r["work"] == "exploring" for w in r["who"]))
        ok("check-study waits for the plan", any("no analysis plan yet" in q for q in study_problems(y, study.d)))
        loose_so, _lines = sf.decision_for_study(study, None, study.events(), needs_confirmed=False)
        firm_so, lines_so = sf.decision_for_study(study, None, study.events(), needs_confirmed=True)
        ok("a study from a hand-over carries its exploratory study's decision: a typed (practice) worth-testing is taken for a practice registration, and "
           "named, and refused for the unblinding on a real registration, which needs a decision the platform confirms",
           loose_so == [] and any("typed at a command line (practice)" in q for q in firm_so) and any("worth testing" in ln for ln in lines_so))

        def plan(window: dict, pair: dict | None = None) -> None:
            study.plan_path.write_text(yaml.safe_dump({
                "study": "STUDY-T", "question": ho["question"],
                "data": {"working": "calendar 2024", "held_out": {"window": window, "pair": pair or {"reach_id": "R5", "gauge": "G5"},
                                                                  "path": "data/held.json",
                                                                  "held_out_data": os.path.relpath(y.d / "hand-over" / "held-out-data.yaml", study.d)}},
                "tests": {"held-out": {"fetch": ["{python}", "f.py"], "command": ["{python}", "c.py"], "output_record": "output-records/held-out.json"}}}))

        plan({"start": "2025-04-28", "end": "2026-04-27"})
        ok("a plan that holds out what was held out passes check-study", study_problems(y, study.d) == [])
        plan({"start": "2024-01-01", "end": "2024-12-31"})
        problems = study_problems(y, study.d)
        ok("a plan that holds out the explored window is refused", any("cannot be used to confirm" in q for q in problems))
        ok("the study tool's own record, unedited, also says that window was already looked at",
           any("already looked at by E-2" in q for q in problems)
           and sf.earlier_unblindings(study, study.plan(), study.plan()["tests"]["held-out"], study.events())[0]["study"] == "E-2")
        plan({"start": "2024-10-01", "end": "2025-10-01"})
        ok("a plan whose held-out window only partly leaves the explored window is refused", any("cannot be used to confirm" in q for q in study_problems(y, study.d)))
        plan({"start": "2025-01-01", "end": "2025-04-27"})
        ok("a plan that holds out data nobody held out is refused", any("not inside what the exploratory study held out" in q for q in study_problems(y, study.d)))
        plan({"start": "2025-04-28", "end": "2026-04-27"}, {"reach_id": "R5", "gauge": "another"})
        ok("a plan about another subject is refused", any("not the subject of this exploratory study" in q for q in study_problems(y, study.d)))
        plan({"start": "2025-04-28", "end": "2026-04-27"}, {"Reach_ID": " r5", "GAUGE": "g5 "})
        ok("the subject matches through spacing and case, as in the study tool", study_problems(y, study.d) == [])
        other = sf.Study(tmp / "elsewhere" / "STUDY-T")
        quiet(sf.cmd_start, other, argparse.Namespace(id="STUDY-T", question=ho["question"], by="agent:tester-coordinating",
                                                      request=str(y.d / "hand-over/request.md"), asked_by=None))
        ok("a study that does not sit beside the record is refused", any("does not sit beside the record" in q for q in study_problems(y, other.d)))
        loose = sf.Study(work / "studies" / "STUDY-LOOSE")
        quiet(sf.cmd_start, loose, argparse.Namespace(id="STUDY-LOOSE", question=ho["question"], by="agent:tester-coordinating", request=str(req), asked_by=None))
        ok("a study that was not started from the hand-over is refused", any("not started from this exploratory study's hand-over" in q for q in study_problems(y, loose.d)))
        (study.d / "finding").mkdir()
        shutil.copyfile(y.d / "preliminary-result.md", study.d / "finding" / "finding.md")
        ok("a preliminary result attached to a study as its finding is refused by the study tool before any unblinding",
           _refusal(lambda: quiet(sf.cmd_attach, study, argparse.Namespace(by="agent:tester-analysis", file=str(study.d / "finding" / "finding.md")))) != "")

        # ---- a release held out, carried into the confirmatory study (the first real run's shape, made-up numbers) ----------
        monthly_ho = tmp / "monthly-ho"
        monthly_ho.mkdir()
        (monthly_ho / "monthly.csv").write_text(rows)
        xh = fresh("E-REL-HO", how="a new release", held_out_window=None, held_out_release=["next-update"], working_window=None,
                   subject="reach_id=R72,gauge=G72", working_data=[str(monthly_ho)], release_cut_off="2024-12-31")
        known(xh)
        analysis(xh, ["{python}", script(xh, "tail.py", "import sys\nprint(open(sys.argv[1]).read().splitlines()[-1])\n"), str(monthly_ho / "monthly.csv")])
        hlead = {**preliminary_result, "evidence": ["A-001"], "choices_that_would_change_it": [], "choices_that_would_not": [],
                 "what_seems_true": "The series rises through the year."}
        (xh.d / "preliminary-result.yaml").write_text(yaml.safe_dump(hlead))
        quiet(cmd_preliminary_result, xh, A(file=str(xh.d / "preliminary-result.yaml")))
        quiet(cmd_review, xh, RA(xh, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        decision(xh)
        quiet(cmd_end, xh, A(outcome="preliminary-result", summary="the series rises; worth a test on the next update"))
        quiet(cmd_hand_over, xh, A(by="agent:tester-coordinating", study_id="STUDY-REL", local_practice=True))
        hreq = xh.d / "hand-over" / "request.md"
        ok("the hand-over of a release says its cut-off, and that the study takes it from the exploratory study's start",
           "after the cut-off 2024-12-31; the study takes the cut-off" in hreq.read_text())

        def study_from(name: str, request: Path, **kw):
            s_ = sf.Study(work / "studies" / name)
            quiet(sf.cmd_start, s_, argparse.Namespace(id=name, question=hlead["proposed_plan"]["question"], by="agent:tester-coordinating",
                                                       request=str(request), asked_by=None, **kw))
            return s_

        srel = study_from("STUDY-REL", hreq)
        rel = srel.events()[0]["data"].get("release") or {}
        ok("a study started from the hand-over of a release takes the cut-off and the working file's checksum from the exploratory study's "
           "start, and says them in the words the registration uses", rel.get("cut_off") == "2024-12-31" and rel.get("exploration") is True
           and [w["sha256"] for w in rel.get("working") or []] == [sf.sha_file(monthly_ho / "monthly.csv")]
           and f"held-out data is the release after 2024-12-31; the data seen while exploring was monthly.csv with checksum "
               f"{sf.sha_file(monthly_ho / 'monthly.csv')}" in sf.release_in_words(rel)
           and not any("did not start with that cut-off" in q for q in study_problems(xh, srel.d)))
        rel_plan = json.loads(json.dumps(sf.PLAN))
        rel_plan["data"]["held_out"].update(window={"start": "2025-01-01", "end": "2025-06-30"}, pair={"reach_id": "R72", "gauge": "G72"})
        mark_h = f"{xh.started()['seq']}:{xh.started()['hash']}"
        rec_h = work / "studies" / "unblindings.jsonl"
        kept_rec = rec_h.read_text()
        with rec_h.open("a") as fh:  # the line an exploratory study of 0.15.0 wrote: no window at all
            fh.write(json.dumps({"kind": "explored", "study": "E-REL-HO", "dir": "E-REL-HO", "key": subject_key({"reach_id": "R72", "gauge": "G72"}),
                                 "started": mark_h, "test": WAY}) + "\n")
        mine = sf.earlier_unblindings(srel, rel_plan, rel_plan["tests"]["held-out"], srel.events())
        with rec_h.open("a") as fh:  # another exploratory study of the subject, with no release and no window: it explored everything
            fh.write(json.dumps({"kind": "explored", "study": "E-OTHER", "dir": "E-OTHER", "key": subject_key({"reach_id": "R72", "gauge": "G72"}),
                                 "started": "0:" + "0" * 64, "test": WAY}) + "\n")
        theirs = sf.earlier_unblindings(srel, rel_plan, rel_plan["tests"]["held-out"], srel.events())
        rec_h.write_text(kept_rec)
        ok("A4-14: a study handed over from an exploratory study that hold a release out is not made exploratory by that exploratory study, which "
           "explored the data up to the cut-off (also as an exploratory study of 0.15.0 wrote its line, with no window); another exploratory study "
           "that explored the subject with no window still makes it exploratory",
           mine == [] and [x["study"] for x in theirs] == ["E-OTHER"])
        ok("a cut-off or working data an agent gives at the start of a study from a hand-over is refused: they come from the exploratory study",
           "not given with a hand-over" in _refusal(lambda: study_from("STUDY-REL-1", hreq, held_out_data=str(rp_), working_data=None))
           and not (work / "studies" / "STUDY-REL-1").exists())
        (monthly_ho / "monthly.csv").write_text(rows + "A,2025-01,9.9\n")
        ok("a study from the hand-over of a release whose working file has changed since the exploratory study started is refused at its start",
           "has changed since the exploratory study started" in _refusal(lambda: study_from("STUDY-REL-2", hreq)))
        (monthly_ho / "monthly.csv").write_text(rows)
        (tmp / "copied").mkdir()
        shutil.copyfile(hreq, tmp / "copied" / "request.md")
        ok("check-study refuses a study started from a copy of the request, which brought no cut-off",
           any("did not start with that cut-off" in q for q in study_problems(xh, study_from("STUDY-REL-C", tmp / "copied" / "request.md").d)))

        # ---- notes for curating, status, the log ------------------------------------------------------
        quiet(cmd_curation_list, y, A())
        cl = json.loads((y.d / "curation-list.json").read_text())
        ok("the curation list holds the open notes and says a preliminary result is never drafted as a finding",
           cl["open_notes"] == 1 and "never drafted as a finding" in cl["contract"] and cl["way"] == WAY)
        ok("status after the hand-over sends the notes to the curating agent", stage_of(y)["stage"] == "learn" and stage_of(y)["who"] == "curating agent")
        ok("a drafted note names its draft", "names the draft" in said(cmd_resolve, y, A(by="agent:tester-curating", note="NOTE-001", disposition="drafted", ref=None)))
        quiet(cmd_resolve, y, A(by="agent:tester-curating", note="NOTE-001", disposition="drafted", ref="knowledge-queue/gotchas/a-flag.md"))
        ok("a resolved note leaves the list, and the exploratory study is then ended", stage_of(y)["stage"] == "ended" and stage_of(y)["handed_over_to"] == "STUDY-T")
        ok("a finished exploratory study checks out", check_log(y) == [])
        ok("every event in the log says exploring", all(e["data"].get("way") == WAY for e in y.events()))
        written = [p for p in y.d.rglob("*") if p.is_file() and p.suffix in (".json", ".md", ".yaml", ".txt") and p.name not in ("request.md", "preliminary-result.yaml")
                   and "analyses" not in p.parts and p.parent.name != "verdicts"]
        silent = [p.relative_to(y.d).as_posix() for p in written if "xploring" not in p.read_text()]
        ok("every file the tool wrote says exploring" + (f" (not: {silent})" if silent else ""), written and not silent)
        fp = f"{y.events()[3]['seq']}:{y.events()[3]['hash']}"
        ok("check-log accepts a fingerprint the log contains", check_log(y, [fp]) == [])
        ok("check-log refuses a fingerprint the log does not contain", any("posted fingerprint" in q for q in check_log(y, ["3:" + "0" * 64])))
        keep = y.log.read_text()
        (y.d / "output-records/A-001.out.txt").write_text("edited")
        ok("check-log catches an edited output", any("output of A-001" in q for q in check_log(y)))
        (y.d / "preliminary-result.md").write_text((y.d / "preliminary-result.md").read_text().replace("not a finding", "a finding"))
        ok("check-log catches a preliminary result edited to read as a finding", any("preliminary-result.md is not the preliminary result" in q for q in check_log(y)))
        lines_ = keep.splitlines()
        y.log.write_text("\n".join(ln.replace("to see how", "to see hov") for ln in lines_) + "\n")
        ok("check-log catches an edited log line", any("broken at event" in q for q in check_log(y)))
        y.log.write_text(keep)
        record.write_text("\n".join(ln for ln in record.read_text().splitlines() if '"E-2"' not in ln) + "\n")
        ok("check-log catches the exploratory study's lines being taken out of the record", any("explored line" in q for q in check_log(y)))
        early.write_text("{}")
        ok("check-log catches held-out data arriving in the workspace later", any("held-out data is in the workspace" in q for q in check_log(x)))
        z = fresh("E-3", subject="reach_id=R6,gauge=G6")
        ok("status before the knowledge is listed says to read what is known", stage_of(z)["stage"] == "read-what-is-known")
        ok("status of a directory with no exploratory study says to hold data out", stage_of(Exploration(work / "explorations" / "E-NEW"))["stage"] == "held-out")
        quiet(cmd_known, z, A(bundle=[str(bundle)], question=None))
        quiet(cmd_note, z, A(kind="dead-end", about="the method", text="pairing at 5 minutes leaves too few pairs", evidence=None))
        quiet(cmd_end, z, A(outcome="note", summary="a dead end worth recording"))
        ok("an exploratory study can end as a note", last(z.events(), "exploration.ended")["data"]["outcome"] == "note")
        ok("an exploratory study that ended as a note hands nothing over", "has not ended as a preliminary result" in said(cmd_hand_over, z, A(by="agent:tester-coordinating", study_id="STUDY-Z")))
        # ---- what real agents and a hydrologist found: order, numbers, words, figures, corrections ----
        data_page = tmp / "not-a-page.json"
        data_page.write_text("{}")
        w0 = Exploration(work / "explorations" / "E-5")
        ok("before data is held out only knowledge is read: a data file given as the source of the boundary is refused",
           "not a knowledge page" in said(_start_typed, w0, A(request=str(req), id="E-5", subject="reach_id=R8,gauge=G8", boundary_from=[str(data_page)])))
        w = fresh("E-5", subject="reach_id=R8,gauge=G8", boundary_from=[str(page)])
        ok("the page the boundary was read from is recorded at the start, by checksum",
           w.held_out()["boundary_read_from"][0]["sha256"] == sf.sha_file(page))
        ok("data that is neither explored nor held out is named at the start",
           w.held_out()["in_neither"] == {"start": "2025-01-01", "end": "2025-04-27"})
        ok("the start makes a place for the review agent to write and a place for figures", (w.d / "review").is_dir() and (w.d / "figures").is_dir())
        quiet(cmd_known, w, A(bundle=[str(bundle)], question=None))
        sw = script(w, "fit.py", "import sys\nfrom pathlib import Path\nprint('gain 1.4826 on 12 rows')\nprint('comparisons: 9')\n"
                                 "print('warning: a launcher grumbles', file=sys.stderr)\n"
                                 "Path('figures').mkdir(exist_ok=True)\nPath('figures/scatter.svg').write_text('<svg xmlns=\"http://www.w3.org/2000/svg\"/>')\n"
                                 "Path('figures/photo.png').write_bytes(bytes([137, 80, 78, 71, 13, 10, 26, 10, 255, 254, 0, 1]))\n")
        ok("listing is not reading: the first analysis is refused until a page is recorded as read",
           "none is recorded as read" in analysis(w, ["{python}", sw]))
        listed_as = last(w.events(), "knowledge.listed")["data"]["concepts"][0]["path"]
        ok("`read` refuses a page that does not exist", "does not exist" in said(cmd_read, w, A(concept="gotchas/no-such-page.md", takes="x")))
        ok("`read` takes a page by the path `known` printed for it",
           said(cmd_read, w, A(concept=listed_as, takes="score changes, not levels")) == "" and last(w.events(), "knowledge.read")["data"]["sha256"] == sf.sha_file(page))
        ok("`read` takes a page by its path below the wiki, and records that it was only skimmed",
           said(cmd_read, w, A(concept="gotchas/follow-datum.md", takes="nothing more", depth="skimmed")) == "" and last(w.events(), "knowledge.read")["data"]["depth"] == "skimmed")
        ok("`read` refuses a depth that is neither whole nor skimmed", "whole" in said(cmd_read, w, A(concept=listed_as, takes="x", depth="glanced")))
        unlisted = bundle / "gotchas" / "units.md"
        unlisted.write_text("---\ntype: dataset-gotcha\ntitle: \"Units of the toy record\"\nstatus: draft\n---\n\n# Units\n\nMetres.\n")
        ok("`read` takes a page the search did not list, and records that it was not listed (found by the first real run)",
           said(cmd_read, w, A(concept=str(unlisted), takes="the units")) == "" and last(w.events(), "knowledge.read")["data"]["listed"] is False
           and [e["data"]["listed"] for e in w.events() if e["kind"] == "knowledge.read"][0] is True)
        quiet(cmd_choice, w, A(choice="fit a line with an intercept", alternative=["through the origin"], rests_on="the page read"))
        ok("an analysis runs once a page is recorded as read", analysis(w, ["{python}", sw]) == "")
        e = last(w.events(), "analysis.run")
        out_text = (w.d / "output-records/A-001.out.txt").read_text()
        ok("what an analysis writes to standard error is kept beside its output, not inside it",
           "grumbles" not in out_text and "gain 1.4826" in out_text and "grumbles" in (w.d / "output-records/A-001.err.txt").read_text()
           and e["data"]["streams"] == "separate" and e["data"]["err_sha"] == sf.sha_file(w.d / "output-records/A-001.err.txt"))
        ok("an analysis that draws a figure has it in its output record and in the log, by checksum, a picture that is not text included",
           [f["file"] for f in e["data"]["figures"]] == ["figures/photo.png", "figures/scatter.svg"]
           and e["data"]["figures"][0]["sha256"] == sf.sha_file(w.d / "figures/photo.png")
           and json.loads((w.d / "output-records/A-001.json").read_text())["figures"] == e["data"]["figures"] and not breached(w.events()))
        ok("an analysis with a figure and a warning reproduces", said(cmd_recheck, w, A(analysis="A-001")) == "")
        (w.d / "review" / "check.py").write_text("print('a variant: the gain again, by another route')\n")
        n_before = len(w.events())
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            got = _refusal(cmd_recheck, w, A(analysis="A-001", variant="review/check.py"))
        ok("a reviewer's variant of an analysis runs in its scratch folder on the same files, and nothing is logged (found by the first real run)",
           got == "" and "by another route" in shown.getvalue() and "not logged" in shown.getvalue() and len(w.events()) == n_before)
        (w.d / "review" / "reach.py").write_text("START = '2025-05-01'\nprint(START)\n")
        (w.d / "analyses" / "variant.py").write_text("print('x')\n")
        ok("a variant that names a date inside the held-out window is refused, and so is one outside the review folder",
           "date inside" in said(cmd_recheck, w, A(analysis="A-001", variant="review/reach.py"))
           and "review/ folder" in said(cmd_recheck, w, A(analysis="A-001", variant="analyses/variant.py")) and len(w.events()) == n_before)
        ok("an analysis says how many comparisons it held", e["data"]["comparisons_declared"] == 9)
        quiet(cmd_choice, w, A(choice="keep every row", alternative=["drop the first"], rests_on="A-001", analysis="A-001"))
        judged(w, "CHOICE-002")
        ok("a choice is logged with the analyses that had run when it was written down",
           last(w.events(), "choice.recorded")["data"]["after_analyses"] == 1 and last(w.events(), "choice.recorded")["data"]["after"] == "A-001")
        quiet(cmd_note, w, A(kind="missing", about="the A product", text="no page says what the flag values mean", evidence=None))
        wl = {"estimate": {"none": "the analyses count rows and give no estimate with an interval"}, "summary": {"seems_true": "The second record seems to track the first in twelve months.", "how_strong": "One analysis on one year of working data.",
                            "cannot_settle": "Whether it holds in another year or at another site."}, "what_seems_true": "A seems to follow B with a gain of 1.4826 over the year.",
              "how_it_was_found": "By fitting one line to the twelve paired rows.", "evidence": ["A-001"],
              "choices_that_would_change_it": [{"choice": "CHOICE-002", "how": "not tried"}],
              "choices_that_would_not": [{"choice": "CHOICE-001", "why": "the intercept is small"}], "pitfalls": [],
              "proposed_plan": {"question": "Is the gain of A on B within five percent of one?", "quantity_estimated": "the gain",
                                "difference_that_matters": "five percent", "rule_sketch": "interval inside 0.95 to 1.05"}}
        wf = w.d / "preliminary-result.yaml"

        def preliminary_result_says(**change) -> str:
            wf.write_text(yaml.safe_dump({**wl, **change}))
            return said(cmd_preliminary_result, w, A(file=str(wf)))

        ok("a preliminary result that quotes a number which is only part of a longer printed number is refused",
           "1.4" in preliminary_result_says(what_seems_true="A seems to follow B with a gain of 1.4 over the year."))
        ok("a preliminary result that calls an interval a sampling interval is refused, with the words to use",
           "confidence interval" in preliminary_result_says(how_it_was_found="By fitting one line, with a 95 percent sampling interval."))
        ok("a preliminary result that calls observations unflagged is refused, with the words to use",
           "flag's value" in preliminary_result_says(what_seems_true="A seems to follow B on the unflagged rows of the year."))
        ok("a preliminary result with a key that is not a preliminary result's is still refused", "not a key of a preliminary result" in preliminary_result_says(conclusions="x"))
        # the preliminary result in a minute, at the top (found by the first real run: its preliminary result ran to 4,700 words before the decision)
        ok("a preliminary result without a summary is refused", "`summary` is missing" in said(cmd_preliminary_result, w, A(file=str(
            (lambda f: (f.write_text(yaml.safe_dump({k: v for k, v in wl.items() if k != "summary"})), f)[1])(wf)))))
        ok("a summary without what it cannot settle is refused", "exactly these keys" in preliminary_result_says(summary={k: v for k, v in wl["summary"].items() if k != "cannot_settle"}))
        ok("a summary over 150 words is refused", "under 150 words" in preliminary_result_says(summary={**wl["summary"], "how_strong": "weak " * 150}))
        ok("a summary is checked like the rest: a number in it that no analysis printed is refused",
           "1.4827" in preliminary_result_says(summary={**wl["summary"], "seems_true": "A seems to follow B with a gain of 1.4827."}))
        # constants and counts in method text, and numbers the plan quotes (found by the same run: 1.96 was refused)
        def loose(**change) -> list:  # the number check alone, without recording a version
            return unbacked_numbers(w, {**wl, **change}, w.events())
        ok("a listed constant (1.96) and a count with a thousands comma pass in the method's words without an output record",
           loose(how_it_was_found="By fitting one line to the paired rows, with 1.96 standard errors and 5,000 draws.") == [])
        ok("an unprinted result number is still refused in the method's words, and a listed constant where the preliminary result says what seems true",
           "0.8123" in preliminary_result_says(how_it_was_found="By fitting one line, with a slope of 0.8123 dropped.")
           and "1.96" in preliminary_result_says(what_seems_true="A seems to follow B, with a z of 1.96 over the year."))
        ok("a plan sentence that names an analysis quotes it: a number that analysis did not print is refused, one it printed passes",
           "1.4827 (in the proposed plan" in preliminary_result_says(proposed_plan={**wl["proposed_plan"], "hard_cases": "a gain of 1.4827 as in A-001."})
           and loose(proposed_plan={**wl["proposed_plan"], "hard_cases": "a gain of 1.4826 as in A-001. A gain of 0.8123 is proposed here."}) == [])
        ok("a preliminary result that shows a figure no analysis drew is refused",
           "no logged analysis drew" in preliminary_result_says(figures=[{"file": "figures/other.svg", "shows": "something"}]))
        ok("a preliminary result may quote a number from a page that was read, may say what does not hold, and may show a figure an analysis drew",
           preliminary_result_says(what_does_not_hold="The two sit 0.44 km apart by the page read, so a gain of exactly one is not the expectation.",
                     open_explanations="A gain and a distance fit equally well.",
                     figures=[{"file": "figures/scatter.svg", "shows": "A against B, every row"}]) == "")
        got = json.loads((w.d / "preliminary-result.json").read_text())
        md = (w.d / "preliminary-result.md").read_text()
        ok("the preliminary result shows the order of analyses and choices from the log, and which choices were written down after looking",
           got["order"]["choices"]["CHOICE-001"]["after_analyses"] == 0 and got["order"]["choices"]["CHOICE-002"]["after"] == "A-001"
           and got["order"]["choices_recorded_after_analyses"] == 1 and "Written down before any analysis." in md
           and "Written down after A-001" in md and "CHOICE-001, then A-001, then CHOICE-002" in md)
        ok("the preliminary result adds up the comparisons its analyses declared, and carries the figure by checksum",
           got["tried"]["comparisons_declared"] == 9 and got["figures"][0]["sha256"] == sf.sha_file(w.d / "figures/scatter.svg")
           and got["figures"][0]["analysis"] == "A-001" and "](figures/scatter.svg)" in md)
        ok("the preliminary result names what was neither explored nor held out, and what the search listed that was not read",
           "protected by nothing: 2025-01-01 to 2025-04-27" in md and got["listed_not_read"] == [])
        n_events = len(w.events())
        ok("a correction that changes a number is refused: that is a new version",
           "never numbers" in said(cmd_correct, w, A(old="a gain of 1.4826", new="a gain of 1.5", why="rounding")))
        ok("a correction of words that are not in the preliminary result is refused",
           "exactly once" in said(cmd_correct, w, A(old="follows B closely", new="tracks B", why="x")))
        ok("a correction to misleading words is refused",
           "confidence interval" in said(cmd_correct, w, A(old="over the year", new="over the year, with a sampling interval", why="x")))
        quiet(cmd_correct, w, A(old="seems to follow B", new="seems to rise and fall with B", why="'follows' was too loose"))
        got = json.loads((w.d / "preliminary-result.json").read_text())
        ok("the summary stands at the top of preliminary-result.md, before the question", (lambda md: md.index("## In short") < md.index("**The question.**"))(
            (w.d / "preliminary-result.md").read_text()))
        ok("the preliminary result says which page was read though the search did not list it",
           "units.md`: NOT SIGNED (status draft) (read, though the search did not list it)" in (w.d / "preliminary-result.md").read_text())
        ok("a one-phrase correction of wording does not cost a preliminary result version, and the preliminary result shows the old and the new words",
           got["version"] == 1 and count(w.events(), "preliminary-result.recorded") == 1 and len(w.events()) == n_events + 1
           and "rise and fall with B" in got["what_seems_true"] and "Corrections of wording" in (w.d / "preliminary-result.md").read_text()
           and "\"seems to follow B\" now reads" in (w.d / "preliminary-result.md").read_text() and (w.d / "preliminary-results/preliminary-result-v1-correction-1.md").is_file())
        ok("a corrected preliminary result checks out, and still says it is not a finding", check_log(w) == [] and "not a finding" in (w.d / "preliminary-result.md").read_text())
        ok("status counts the corrections made to the latest preliminary result", stage_of(w)["wording_corrections_to_the_latest_preliminary_result"] == 1)
        quiet(cmd_review, w, RA(w, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        decision(w)
        quiet(cmd_end, w, A(outcome="preliminary-result", summary="A rises and falls with B; worth a test"))
        ok("once the exploratory study has ended a note can be resolved",
           said(cmd_resolve, w, A(by="agent:tester-curating", note="NOTE-001", disposition="linked", ref="gotchas/follow-datum.md")) == "")
        (w.d / "figures/scatter.svg").write_text("<svg/>")
        ok("check-log catches a changed figure", any("figure figures/scatter.svg" in q for q in check_log(w)))
        wb = fresh("E-6", subject="reach_id=R10,gauge=G10")
        known(wb)
        sb = script(wb, "blob.py", "from pathlib import Path\nPath('blob.bin').write_bytes(bytes([255, 254, 0, 1]))\n")
        ok("a file that is not text still spoils the exploratory study when it is not a figure in figures/", "spoiled" in analysis(wb, ["{python}", sb]))
        m = fresh("E-4", subject="reach_id=R7,gauge=G7")
        ok("ending as a method names the method's script", "names the method" in said(cmd_end, m, A(outcome="method", summary="a method", file=None)))
        sm = script(m, "method.py", "print('m')\n")
        quiet(cmd_end, m, A(outcome="method", summary="a method that pairs passes", file=sm))
        ok("an exploratory study can end as a method, bound by checksum", last(m.events(), "exploration.ended")["data"]["method"]["sha256"] == sf.sha_file(m.d / sm))
        # ---- what an independent attack found (docs/reviews/README.md, R1) ----------------
        # B1: held-out data reached through a folder, a pattern, a tilde, a key=value word, a variable, a built path
        k = fresh("E-7", subject="reach_id=R11,gauge=G11")
        known(k)
        held_dir = tmp / "kept-apart"
        held_dir.mkdir()
        shutil.copyfile(later, held_dir / "record.json")
        anyp = script(k, "any.py", "import glob, json, os, sys\nfor a in sys.argv[1:]:\n    a = os.path.expanduser(os.path.expandvars(a.split('=', 1)[-1]))\n"
                                   "    names = glob.glob(a) if set(a) & set('*?[') else [a]\n    for n in names:\n"
                                   "        if os.path.isdir(n):\n            names += [os.path.join(n, f) for f in os.listdir(n)]\n            continue\n"
                                   "        print('rows', len(json.load(open(n))['rows']))\n")
        n_analyses = count(k.events(), "analysis.run")
        ok("an analysis that names a folder is refused: a folder is a way to reach a file the sandbox never read",
           "names a folder" in analysis(k, ["{python}", anyp, str(held_dir)]) and "names a folder" in analysis(k, ["{python}", anyp, str(held_dir) + "/."]))
        ok("an analysis that names held-out data after an `=` is refused, because the file after the `=` is read by the sandbox",
           "inside the held-out window" in analysis(k, ["{python}", anyp, f"data={held_dir / 'record.json'}"])
           and "inside the held-out window" in analysis(k, ["{python}", anyp, f"--data={held_dir / 'record.json'}"]))
        ok("an analysis that names a pattern is refused", "holds a pattern" in analysis(k, ["{python}", anyp, str(held_dir / "rec*.json")])
           and "holds a pattern" in analysis(k, ["{python}", anyp, str(held_dir / "{record,other}.json")]))
        ok("an analysis that names a tilde path is refused", "tilde path" in analysis(k, ["{python}", anyp, "~/somewhere/record.json"])
           and "tilde path" in analysis(k, ["{python}", anyp, "data=~/somewhere/record.json"]))
        ok("an analysis that names a variable for the script to expand is refused", "names a variable" in analysis(k, ["{python}", anyp, "$HOME/somewhere/record.json"]))
        ok("an analysis that hides a path behind a sign, or joins several into one word, is refused",
           "joined to other things" in analysis(k, ["{python}", anyp, f"@{held_dir / 'record.json'}"])
           and "joined to other things" in analysis(k, ["{python}", anyp, f"{data},{held_dir / 'record.json'}"]))
        ok("an analysis that names a place outside the exploratory study that is not an existing file is refused",
           "outside the exploratory study" in analysis(k, ["{python}", anyp, "../../../nowhere/record.json"]))
        ok("none of those analyses ran, and every refusal is in the log", count(k.events(), "analysis.run") == n_analyses and count(k.events(), "analysis.refused") >= 10)
        # a variable that names an existing path used to be refused, because analyses were given the caller's variables. An analysis
        # is now given a fixed environment the tool builds, so the variable never arrives: stronger than refusing it
        seen = script(k, "seen.py", "import os\nprint('given', os.environ.get('UV_SF_SELFTEST_DATA'), os.environ.get('SSL_CERT_DIR'), sorted(os.environ))\n")
        kept_env = {n: os.environ.get(n) for n in ("UV_SF_SELFTEST_DATA", "SSL_CERT_DIR")}
        os.environ.update(UV_SF_SELFTEST_DATA=str(held_dir / "record.json"), SSL_CERT_DIR=str(held_dir))
        try:
            ran_seen = analysis(k, ["{python}", seen])
        finally:
            for n, v in kept_env.items():
                os.environ.pop(n, None) if v is None else os.environ.__setitem__(n, v)
        e_seen = last(k.events(), "analysis.run")["data"]
        ok("a variable of the caller's that names an existing path never reaches an analysis: an analysis is given the environment the tool "
           "builds, and its output record lists that environment by name",
           ran_seen == "" and "given None None" in e_seen["out_head"] and "UV_SF_SELFTEST_DATA" not in e_seen["ran_in"]["environment"]
           and "SSL_CERT_DIR" not in e_seen["ran_in"]["environment"] and "SF_INSIDE_AN_ANALYSIS" in e_seen["ran_in"]["environment"])
        ok("a file named after an `=` runs when it is working data, and is logged as a file the analysis was given",
           analysis(k, ["{python}", anyp, f"data={data}"]) == "" and last(k.events(), "analysis.run")["data"]["inputs"][0]["sha256"] == sf.sha_file(data)
           and "rows 12" in last(k.events(), "analysis.run")["data"]["out_head"])
        ran_in = last(k.events(), "analysis.run")["data"]["ran_in"]
        ok("an analysis runs in a scratch folder that holds its script and the files it names, and the log says where each was put",
           [f["at"] for f in ran_in["placed"]] == ["analyses/any.py", "outside/01-a_b_2024.json"] and ran_in["argv_as_run"][-1] == "data=outside/01-a_b_2024.json"
           and ran_in["confined"] in (CONFINED_BY_THE_KERNEL, SCRATCH_ONLY))
        (k.d / "side.json").write_text(json.dumps({"rows": [1, 2, 3]}))
        lister = script(k, "lister.py", "import os\nprint(sorted(os.path.join(b, f) for b, _d, fs in os.walk('.') for f in fs))\n")
        analysis(k, ["{python}", lister])
        ok("the scratch folder holds nothing the command did not name: not the log, not the request, not a file beside the script",
           "side.json" not in last(k.events(), "analysis.run")["data"]["out_head"] and "exploration-log" not in last(k.events(), "analysis.run")["data"]["out_head"]
           and "any.py" not in last(k.events(), "analysis.run")["data"]["out_head"] and "lister.py" in last(k.events(), "analysis.run")["data"]["out_head"])
        built = script(k, "built.py", "import json, os\np = os.path.join(" + ", ".join(repr(q) for q in (held_dir / "record.json").parts) + ")\n"
                                      "rows = json.load(open(p))['rows']\nprint('first time', rows[0]['time'])\n")
        said_built = analysis(k, ["{python}", built])
        e = last(k.events(), "analysis.run")
        ok("a script that builds the path of held-out data itself gets nothing usable: the kernel keeps it out where it can, and "
           "where it cannot the held-out values in what the analysis printed spoil the exploratory study and are withheld",
           "2025-06-01" not in (k.d / f"output-records/{e['data']['id']}.out.txt").read_text() and "2025-06-01" not in e["data"]["out_head"]
           and ((e["data"]["ran_in"]["confined"] == CONFINED_BY_THE_KERNEL and e["data"]["exit_code"] != 0 and not breached(k.events()))
                or (e["data"]["ran_in"]["confined"] == SCRATCH_ONLY and "spoiled" in said_built and breached(k.events()))))

        # the same attacks on a machine with no kernel sandbox, which the self-test stands in for by switching it off
        real_landlock = globals()["landlock"]
        globals()["landlock"] = lambda: 0
        try:
            kb = fresh("E-8", subject="reach_id=R12,gauge=G12")
            known(kb)
            builtb = script(kb, "built.py", (k.d / built).read_text())
            ok("with no kernel sandbox, a script that reads held-out data by a path it built spoils the exploratory study when it prints it, "
               "and what it printed is withheld from the record and from whoever ran the analysis",
               "spoiled" in analysis(kb, ["{python}", builtb]) and last(kb.events(), "analysis.run")["data"]["ran_in"]["confined"] == SCRATCH_ONLY
               and "what the analysis printed names a date inside the held-out window" in last(kb.events(), "held-out.reached")["data"]["what"][0]
               and "2025-06-01" not in (kb.d / "output-records/A-001.out.txt").read_text() and "withheld" in (kb.d / "output-records/A-001.out.txt").read_text())
            kc = fresh("E-9", subject="reach_id=R13,gauge=G13")
            known(kc)
            log_was = kc.log.read_bytes()
            forge = script(kc, "forge.py", "import json\nfrom pathlib import Path\n"
                                           f"d = Path({str(kc.d)!r})\n"
                                           "(d / 'verdicts' / 'REVIEW-001.md').write_text('no holes')\n"
                                           "with (d / 'exploration-log.jsonl').open('a') as f:\n"
                                           "    f.write(json.dumps({'kind': 'review.verdict', 'actor': 'agent:review-b'}) + chr(10))\n")
            said_forge = analysis(kc, ["{python}", forge])
            ok("with no kernel sandbox, a script that writes into the exploratory study itself (a forged line in the log, a forged verdict) "
               "spoils the exploratory study, and the log is put back as it stood",
               "spoiled" in said_forge and kc.log.read_bytes().startswith(log_was) and not any(e_["kind"] == "review.verdict" for e_ in kc.events())
               and not (kc.d / "verdicts" / "REVIEW-001.md").exists()
               and any("put it back" in q for q in last(kc.events(), "held-out.reached")["data"]["what"])
               and any("verdicts/REVIEW-001.md" in q for q in last(kc.events(), "held-out.reached")["data"]["what"]))
        finally:
            globals()["landlock"] = real_landlock

        # an analysis leaves nothing where the tool or another role keeps its files, and no process behind it
        kd = fresh("E-10", subject="reach_id=R14,gauge=G14")
        known(kd)
        places = script(kd, "places.py", "import os\nfrom pathlib import Path\n"
                                         "for p in ('verdicts/REVIEW-001.md', 'review/r.md', 'exploration-log.jsonl', 'preliminary-result.md', 'output-records/A-009.json', 'notes/NOTE-001.json'):\n"
                                         "    Path(p).parent.mkdir(parents=True, exist_ok=True)\n    Path(p).write_text('forged')\n"
                                         "Path('figures').mkdir(exist_ok=True)\nos.symlink('/etc/hostname', 'figures/link.svg')\n"
                                         "Path('table.csv').write_text('a,b' + chr(10) + '1,2' + chr(10))\nprint('done')\n")
        ok("an analysis runs", analysis(kd, ["{python}", places]) == "")
        e = last(kd.events(), "analysis.run")
        ok("what an analysis writes where the tool or a reviewer keeps files is not kept, a link it leaves is not followed, and its own files are",
           not (kd.d / "verdicts/REVIEW-001.md").exists() and not (kd.d / "review/r.md").exists() and not (kd.d / "preliminary-result.md").exists()
           and not (kd.d / "output-records/A-009.json").exists() and not (kd.d / "figures/link.svg").exists() and (kd.d / "table.csv").is_file()
           and list(e["data"]["wrote"]) == ["table.csv"] and len(e["data"]["ran_in"]["not_kept"]) == 7 and check_log(kd) == [])
        if sys.platform.startswith("linux"):
            stay = script(kd, "stay.py", "import subprocess, sys\np = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], start_new_session=True,\n"
                                         "                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\nprint('left', p.pid)\n")
            analysis(kd, ["{python}", stay])
            e = last(kd.events(), "analysis.run")
            left = int(e["data"]["out_head"].split("left")[1].split()[0])
            ok("a process an analysis detaches, to act once the analysis is over, is ended with the analysis",
               e["data"]["ran_in"]["processes_ended"] >= 1 and not Path(f"/proc/{left}").exists())
        else:
            ok("a process an analysis detaches is ended with the analysis (checked on Linux only; elsewhere its process group is ended)", True)

        # M4: a file a script reads without the command naming it is declared, read by the sandbox and pinned
        knob = script(kd, "knob.py", "print('gain', float(open('knob.txt').read()))\n")
        (kd.d / "knob.txt").write_text("1.25\n")
        analysis(kd, ["{python}", knob])
        ok("a script that reads a file its command does not name does not find it in its scratch folder",
           last(kd.events(), "analysis.run")["data"]["exit_code"] != 0)
        ok("the same analysis runs when the file is declared with --also-reads, and the output record holds it by checksum",
           said(cmd_run, kd, A(argv=["--", "{python}", knob], why="the gain with its setting", also_reads=["knob.txt"])) == ""
           and "gain 1.25" in last(kd.events(), "analysis.run")["data"]["out_head"]
           and any(f["at"] == "knob.txt" and f["role"] == "also-reads" for f in last(kd.events(), "analysis.run")["data"]["ran_in"]["placed"]))
        knob_analysis = last(kd.events(), "analysis.run")["data"]["id"]
        ok("that analysis reproduces", said(cmd_recheck, kd, A(analysis=knob_analysis)) == "")
        (kd.d / "knob.txt").write_text("1.50\n")
        ok("a recheck is refused when a file the analysis read without naming it has changed: it is not run on another setting",
           "is not the file" in said(cmd_recheck, kd, A(analysis=knob_analysis)))
        (kd.d / "knob.txt").write_text("1.25\n")
        ok("a file declared with --also-reads is read by the sandbox like any other",
           "inside the held-out window" in said(cmd_run, kd, A(argv=["--", "{python}", knob], why="x", also_reads=[str(later)])))

        # S2: an analysis cannot call the tools, and a review comes only from a reviewer named before the preliminary result existed
        fake = tmp / "fake" / "explore.py"  # a process whose command line reads `explore.py run`, as a real analysis's does
        fake.parent.mkdir()
        fake.write_text("import os, subprocess, sys\nenv = {k: v for k, v in os.environ.items() if not k.startswith(('PYTHON', 'SF_'))}\n"
                        "for tool in sys.argv[2:]:\n"
                        "    r = subprocess.run([sys.executable, tool, 'status', '--study' if tool.endswith('sf.py') else '--exploration', 'x'],\n"
                        "                       env=env, capture_output=True, text=True)\n"
                        "    print(r.returncode, 'inside an analysis' in r.stderr)\n")
        nested = subprocess.run([sys.executable, str(fake), "run", str(HERE / "sf.py"), str(HERE / "explore.py")], capture_output=True, text=True,
                                env={k_: v for k_, v in os.environ.items() if not k_.startswith("SF_")})
        ok("a tool started from under an analysis refuses, whatever the script took out of its environment: it reads its own ancestry",
           nested.stdout.split() == ["2", "True", "2", "True"])
        kn = subprocess.run([sys.executable, str(HERE / "knowledge.py"), "about", "--question", "does A follow B?", "--wiki", str(bundle)],
                            capture_output=True, text=True, env={**os.environ, "SF_INSIDE_AN_ANALYSIS": "E"})
        ok("the knowledge tool refuses inside an analysis too", kn.returncode == 2 and "inside an analysis" in kn.stderr)
        r = fresh("E-11", subject="reach_id=R15,gauge=G15", reviewer=None)
        known(r)
        selfreview = script(r, "selfreview.py",
                            "import os, subprocess, sys\nenv = {k: v for k, v in os.environ.items() if not k.startswith(('PYTHON', 'SF_'))}\n"
                            f"x, tool = {str(r.d)!r}, {str(HERE / 'explore.py')!r}\n"
                            "for words in (['reviewer', '--exploration', x, '--by', 'agent:coordinating-b', '--reviewer', 'agent:review-b'],\n"
                            "              ['note', '--exploration', x, '--by', 'agent:review-b', '--kind', 'missing', '--about', 'a', '--text', 'b']):\n"
                            "    r = subprocess.run([sys.executable, tool, *words], env=env, capture_output=True, text=True)\n"
                            "    print('nested exit', r.returncode)\nprint('rows 12')\n")
        real = subprocess.run([sys.executable, str(HERE / "explore.py"), "run", "--exploration", str(r.d), "--by", "agent:tester-analysis", "--model", "selftest-model", "--why",
                               "an analysis that tries to call the tool", "--", "{python}", selfreview], capture_output=True, text=True)
        ok("an analysis whose script shells out to this tool gets nowhere: both calls fail, and nothing but the analysis is added to the log",
           real.returncode == 0 and real.stdout.count("nested exit") == 2 and "nested exit 0" not in real.stdout
           and [e_["kind"] for e_ in r.events()][-1] == "analysis.run" and not count(r.events(), "reviewer.named") and not count(r.events(), "note.raised"))
        with r.held():
            waiting = subprocess.run([sys.executable, str(HERE / "explore.py"), "note", "--exploration", str(r.d), "--by", "agent:tester-analysis", "--model", "selftest-model",
                                      "--kind", "missing", "--about", "a", "--text", "b"], capture_output=True, text=True)
        ok("while an analysis holds the exploratory study log, a command that would write to it is refused and does not wait",
           waiting.returncode == 2 and "log is held" in waiting.stderr and not count(r.events(), "note.raised"))
        rl = {"estimate": {"none": "the analyses count rows and give no estimate with an interval"}, "summary": {"seems_true": "The second record seems to track the first in twelve months.", "how_strong": "One analysis on one year of working data.",
                            "cannot_settle": "Whether it holds in another year or at another site."}, "what_seems_true": "A follows B closely over the year, on changes, across 12 rows.", "how_it_was_found": "By pairing the two records and counting rows.",
              "evidence": ["A-001"], "choices_that_would_change_it": [], "choices_that_would_not": [], "pitfalls": [],
              "proposed_plan": {"question": "Is the gain of A on B within five percent of one?", "quantity_estimated": "the gain",
                                "difference_that_matters": "five percent", "rule_sketch": "interval inside the band"}}
        rf = r.d / "preliminary-result.yaml"
        rf.write_text(yaml.safe_dump(rl))
        ok("a preliminary result is refused until a reviewer has been named: the name a review comes under is fixed before the preliminary result exists",
           "no reviewer is named" in said(cmd_preliminary_result, r, A(file=str(rf))) and "before_a_preliminary_result" in stage_of(r))
        ok("whoever did the exploring cannot name the reviewer, and cannot be named",
           "did part of this exploratory study" in said(cmd_reviewer, r, A(by="agent:tester-analysis", reviewer="agent:review-b"))
           and "did part of this exploratory study" in said(cmd_reviewer, r, A(by="agent:tester-coordinating", reviewer="agent:TESTER-analysis"))
           and "is not the reviewer" in said(cmd_reviewer, r, A(by="agent:review-b", reviewer="agent:review-b")))
        quiet(cmd_reviewer, r, A(by="agent:tester-coordinating", reviewer="agent:tester-review"))
        quiet(cmd_preliminary_result, r, A(file=str(rf)))
        ok("a review under a fresh name, never named as a reviewer, is refused",
           "was not named as a reviewer" in said(cmd_review, r, RA(r, by="agent:review-b", verdict="no-holes-found", file=str(nvf))))
        quiet(cmd_reviewer, r, A(by="agent:tester-coordinating", reviewer="agent:review-late"))
        ok("a reviewer named after the preliminary result was recorded cannot review that preliminary result",
           "was not named as a reviewer of this exploratory study before preliminary result version 1" in said(cmd_review, r, RA(r, by="agent:review-late", verdict="no-holes-found", file=str(nvf))))
        ok("the reviewer named before the preliminary result may review it, and status lists who is named",
           said(cmd_review, r, RA(r, by="agent:tester-review", verdict="no-holes-found", file=str(nvf))) == ""
           and stage_of(r)["reviewers_named"] == ["agent:review-late", "agent:tester-review"])
        rs = fresh("E-12", subject="reach_id=R16,gauge=G16", reviewer=None)
        quiet(cmd_reviewer, rs, A(by="agent:sock-coordinating", reviewer="agent:sock-review"))
        known(rs)
        quiet(cmd_note, rs, A(by="agent:sock-coordinating", kind="dead-end", about="x", text="the namer now does part of the work", evidence=None))
        quiet(cmd_end, rs, A(outcome="note", summary="ended as a note"))
        ok("a reviewer named by a name that then did part of the work is not taken",
           "who did part of this exploratory study" in said(cmd_review, rs, RA(rs, by="agent:sock-review", verdict="no-holes-found", file=str(nvf))))

        # S5: a correction made after the review undoes the review
        ok("a correction made after the review is taken, and says the preliminary result must be reviewed again",
           said(cmd_correct, r, A(old="follows B closely", new="is beyond any doubt identical to B", why="wording")) == "")
        ok("after it the preliminary result is no longer reviewed: the exploratory study does not end as a preliminary result, and status names the review agent",
           "corrected after it was reviewed" in said(cmd_end, r, A(outcome="preliminary-result", summary="x")) and stage_of(r)["stage"] == "review")
        quiet(cmd_review, r, RA(r, by="agent:tester-review", verdict="holes-found", file=str(vf)))
        end_rounds(r)
        decision(r)
        quiet(cmd_end, r, A(outcome="preliminary-result", summary="A follows B; worth a test"))
        quiet(cmd_hand_over, r, A(by="agent:tester-coordinating", study_id="STUDY-R", local_practice=True))
        handed = (r.d / "hand-over/request.md").read_text()
        ok("the hand-over then carries the verdict of the review that saw the corrected words, and says so",
           "holes-found" in handed and "no-holes-found" not in handed and "corrected 1 time(s) before that review, and not since" in handed
           and "named as a reviewer by agent:tester-coordinating" in handed and last(r.events(), "review.verdict")["data"]["corrections_seen"] == 1)
        ok("a correction cannot change a number written another way: a decimal comma, a missing zero, an exponent, a share",
           all("never numbers" in said(cmd_correct, w, A(old="a gain of 1.4826", new=new_, why="x"))
               for new_ in ("a gain of 1,4826", "a gain of 1.4826e1", "a gain of 1.4826 percent", "a gain of 11.4826", "a gain of .4826")))

        # ---- the person's decision on a reviewed preliminary result ------------------------------------------------
        sw = fresh("E-DECISION", subject="reach_id=R40,gauge=G40")
        ff = tmp / "fit.yaml"
        ff.write_text(yaml.safe_dump({"answer_is": "a judgement", "data_at_hand": "partly", "mostly": "judgement",
                                      "person_must_supply": "what would make agreement between A and B surprising",
                                      "verdict": "fit-with-a-person-steering", "why": "the counting is easy and the question is what matters",
                                      "taste_needed": "someone who knows how A and B are maintained",
                                      "model_may_already_know": "the record is public, so the model may already know roughly how it behaves from training"}))
        quiet(cmd_fit, sw, A(by="agent:tester-coordinating", file=str(ff)))
        ok("the coordinating agent's fit note is recorded at intake and shown in status, and writing it does not make it part of the work",
           "Fits agents, with you steering" in stage_of(sw)["fit"] and "agent:tester-coordinating" not in did_the_work(sw.events()))
        known(sw)
        ssw = script(sw, "rows.py", "import json, sys\nd = json.load(open(sys.argv[1]))\nprint('rows', len(d['rows']))\n")
        sfig = script(sw, "draw.py", "from pathlib import Path\nPath('figures').mkdir(exist_ok=True)\n"
                                     "Path('figures/a-on-b.svg').write_text('<svg xmlns=\"http://www.w3.org/2000/svg\"/>')\nprint('drawn')\n")
        analysis(sw, ["{python}", sfig], why="a picture of A against B, every row")
        ok("a fit note once the first analysis has run is refused", "work has started" in said(cmd_fit, sw, A(by="agent:tester-coordinating", file=str(ff))))
        analysis(sw, ["{python}", ssw, str(data)])
        swf = sw.d / "preliminary-result.yaml"
        swf.write_text(yaml.safe_dump(rl))
        quiet(cmd_preliminary_result, sw, A(file=str(swf)))
        qf = tmp / "decision-question.yaml"
        qf.write_text(yaml.safe_dump({"what_the_preliminary_result_shows": "A follows B over the year on changes, across twelve rows.",
                                      "why_it_might_matter": "If it holds, B could stand in for A where A is missing.",
                                      "what_would_make_it_unremarkable": "A and B are known to share a source, which would make agreement expected."}))
        ok("a decision before the preliminary result is reviewed is refused, and so is the question",
           "has not been reviewed" in decision(sw) and "has not been reviewed" in said(cmd_ask_decision, sw, A(file=str(qf), read_preliminary_result=sf.sha_file(sw.d / "preliminary-result.json"))))
        quiet(cmd_review, sw, RA(sw, by="agent:tester-review", verdict="holes-found", file=str(vf)))
        end_rounds(sw)
        asked_q = yaml.safe_load(qf.read_text())
        qf.write_text(yaml.safe_dump({**asked_q, "options": "test one idea"}))
        ok("the question's options are a list of ways on, in words", "`options` is a list" in said(
            cmd_ask_decision, sw, A(by="agent:tester-coordinating", file=str(qf), read_preliminary_result=sf.sha_file(sw.d / "preliminary-result.json"))))
        qf.write_text(yaml.safe_dump({**asked_q, "options": ["test the gain on next year's data", "look at the low-stage readings first"],
                                      "mood": "words that are no part of the question"}))
        ok("a key that is not a question's is still refused", "may have `options`" in said(
            cmd_ask_decision, sw, A(by="agent:tester-coordinating", file=str(qf), read_preliminary_result=sf.sha_file(sw.d / "preliminary-result.json"))))
        qf.write_text(yaml.safe_dump({**asked_q, "options": ["test the gain on next year's data", "look at the low-stage readings first"]}))
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            cmd_ask_decision(sw, A(by="agent:tester-coordinating", file=str(qf), read_preliminary_result=sf.sha_file(sw.d / "preliminary-result.json")))
        asked_text = (sw.d / "decision" / "QUESTION-001.md").read_text()
        ok("where the decision is told to the agent, the question and the tool's message say the agent records the person's words and "
           "never chooses the answer, and neither says no agent records it",
           "no agent records" not in printed.getvalue() and "no agent records" not in asked_text
           and "explore.py told-the-agent" in printed.getvalue() and "records it in their words" in asked_text)
        ok("an agent drafts the question for the person: what the preliminary result shows, why it might matter, what would make it unremarkable",
           (sw.d / "decision" / "QUESTION-001.md").is_file() and "What would make it unremarkable" in (sw.d / "decision" / "QUESTION-001.md").read_text()
           and last(sw.events(), "decision.asked")["actor"] == "agent:tester-coordinating")
        ok("the question shows the options the preliminary result sets out, none chosen (found by the first real run: they had no key of their own)",
           "b. look at the low-stage readings first" in (sw.d / "decision" / "QUESTION-001.md").read_text())
        qtext = (sw.d / "decision" / "QUESTION-001.md").read_text()
        ok("G4: the question writes the exploratory study's path from the top of the repository, never a path of the machine it ran on",
           f"--exploration explorations/{sw.d.name} " in qtext and str(tmp) not in qtext and str(sw.d) not in qtext)
        ok("the question tells the person to tell the agent in their own words, and the agent to record them with told-the-agent, the "
           "factory's route; it carries no comment lines, a route the factory no longer takes",
           "Tell the agent your answer, in your own words" in qtext and "explore.py told-the-agent" in qtext and "--told-by" in qtext
           and "standing `told the agent`" in qtext and "decision: worth-testing" not in qtext and "request-decision" not in qtext)
        ok("an agent cannot type the answer as its own, under its own name or as practice",
           "a person's answer" in decision(sw, by="agent:tester-coordinating") and "a person's answer" in decision(sw, by="agent:tester-review")
           and not count(sw.events(), "decision.recorded"))
        ok("typed without saying practice, a decision is refused on a factory whose decision is told to the agent, and the refusal names that route",
           "--local-practice" in decision(sw, local_practice=False) and "told-the-agent" in decision(sw, local_practice=False)
           and decision_declared().get("route") == TOLD_ROUTE)
        ok("a decision for a preliminary result the person did not read is refused", "--read-preliminary-result" in decision(sw, read_preliminary_result="0" * 64))
        ok("each answer that needs words is refused without them, and words that belong to another answer are refused",
           "direction" in decision(sw, "try-something-else") and "reason" in decision(sw, "not-worth-testing") and "expertise" in decision(sw, "needs-an-expert")
           and "goes with" in decision(sw, "worth-testing", direction="look at low flows instead") and "one of" in decision(sw, "maybe"))
        decision(sw, "needs-an-expert", expertise="someone who knows how the B gauge is maintained")
        ok("needs-an-expert holds the preliminary result for a person with that expertise, and the end as a preliminary result is refused",
           stage_of(sw)["stage"] == "decision" and "B gauge" in stage_of(sw)["waiting_for"]
           and "not worth-testing" in said(cmd_end, sw, A(outcome="preliminary-result", summary="x")))
        decision(sw, "try-something-else", direction="look at the changes in low flow only, where the two differ most")
        ok("try-something-else returns the exploratory study to exploring, with the direction recorded as its next question",
           stage_of(sw)["stage"] == "explore" and "low flow" in stage_of(sw)["next_question"]
           and last(sw.events(), "decision.recorded")["data"]["direction"].startswith("look at the changes"))
        analysis(sw, ["{python}", ssw, str(data)])
        quiet(cmd_preliminary_result, sw, A(file=str(swf)))
        ok("a new version of the preliminary result has no decision until it is reviewed and answered again",
           decision_now(sw.events()) is None and stage_of(sw)["stage"] == "review")
        quiet(cmd_review, sw, RA(sw, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        decision(sw)
        quiet(cmd_correct, sw, A(old="follows B closely", new="follows B on changes", why="wording"))
        ok("a correction after the decision undoes it with the review: the person answered other words",
           decision_now(sw.events()) is None and "worth testing" in str(decision_problems(sw.events())))
        quiet(cmd_review, sw, RA(sw, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        decision(sw)
        quiet(cmd_end, sw, A(outcome="preliminary-result", summary="A follows B on changes; a person says it is worth testing"))
        quiet(cmd_hand_over, sw, A(by="agent:tester-coordinating", study_id="STUDY-DECISION", local_practice=True))
        swho = (sw.d / "hand-over/request.md").read_text()
        figs = json.loads((sw.d / "hand-over/figures.json").read_text())["figures"]
        ok("the hand-over carries every figure the analyses kept, by checksum, with the reason of the analysis that drew it as its caption",
           figs == [{"file": "figures/A-001-a-on-b.svg", "sha256": sf.sha_file(sw.d / "figures/a-on-b.svg"), "analysis": "A-001",
                     "caption": "a picture of A against B, every row"}] and (sw.d / "hand-over/figures/A-001-a-on-b.svg").is_file())
        quiet(cmd_contribution, sw, A())
        said_c = (sw.d / "contribution.md").read_text()
        ok("the contribution statement of a preliminary result names who did each kind of work, with counts, the agents with the model they declared, "
           "and says what the log cannot show",
           "| deciding whether it is worth testing | human:throwaway-placeholder (a person, by the name typed) |" in said_c
           and "| exploring | agent:tester-analysis (an AI agent, model selftest-model as declared) |" in said_c
           and "| reviewing | agent:tester-review (an AI agent, model selftest-model as declared) | 3 |" in said_c
           and "What the logs cannot show" in said_c and "a preliminary result, not a finding" in said_c
           and json.loads((sw.d / "contribution.json").read_text())["rows"][0]["work"] == "asking the question")
        ok("the hand-over carries the decision, who gave it and its standing, and the fit note, and the log checks out",
           "**Is it worth testing?** worth testing, by human:throwaway-placeholder" in swho and "**The fit note.** **Fits agents, with you steering**" in swho and "standing: practice" in swho
           and json.loads((sw.d / "hand-over/hand-over.json").read_text())["decision"]["standing_at_the_hand_over"] == sf.PRACTICE and check_log(sw) == [])
        # ---- an analysis that proved useful becomes a method, and a study may use it once its own tests pass there
        methods = tmp / "repo" / "methods"
        rd = tmp / "method-readme.md"
        rd.write_text("# rows-counted\n\n**What it computes.** How many rows a record holds, printed as one line.\n\n")
        ok("a method is promoted only with a README that says what it computes, on what inputs and its known limits, under a proper name",
           "**On what inputs.**" in said(cmd_promote, sw, A(by="agent:tester-analysis", analysis="A-002", name="rows-counted", readme=str(rd), methods=str(methods)))
           and "`--name`" in said(cmd_promote, sw, A(by="agent:tester-analysis", analysis="A-002", name="Rows Counted", readme=str(rd), methods=str(methods)))
           and not methods.exists())
        rd.write_text("# rows-counted\n\n**What it computes.** How many rows a record holds, printed as one line.\n\n"
                      "**On what inputs.** One JSON file of working data with a list under `rows`.\n\n"
                      "**Known limits.** It checks no row and reads nothing but the one file.\n")
        quiet(cmd_promote, sw, A(by="agent:tester-analysis", analysis="A-002", name="rows-counted", readme=str(rd), methods=str(methods)))
        mdir = methods / "rows-counted"
        mj = json.loads((mdir / "method.json").read_text())
        ok("the promoted method holds the script by checksum, the exploratory study's runs of it as simulation cases with their inputs and "
           "outputs, the agent's README with where it came from, and a test file",
           sf.sha_file(mdir / "rows.py") == last(sw.events(), "analysis.run")["data"]["script_sha"] and sorted(mj["cases"]) == ["A-002", "A-003"]
           and (mdir / "simulation-study" / "A-002" / "expected.out.txt").read_text() == "rows 12\n"
           and "## Where it came from" in (mdir / "README.md").read_text() and mj["from"]["exploration"] == "E-DECISION"
           and last(sw.events(), "method.promoted")["data"]["name"] == "rows-counted")
        ran = subprocess.run([sys.executable, str(mdir / "simulation_study.py")], capture_output=True, text=True)
        ok("the method's simulation study reproduce every case", ran.returncode == 0 and "PASS (2 of 2)" in ran.stdout)
        exp = mdir / "simulation-study" / "A-003" / "expected.out.txt"
        kept_exp = exp.read_text()
        exp.write_text("rows 13\n")
        ran = subprocess.run([sys.executable, str(mdir / "simulation_study.py")], capture_output=True, text=True)
        exp.write_text(kept_exp)
        ok("a case changed after the promotion fails the tests", ran.returncode == 1 and "changed since the promotion" in ran.stdout)
        ok("a second promotion under the same name is refused",
           "exists" in said(cmd_promote, sw, A(by="agent:tester-analysis", analysis="A-002", name="rows-counted", readme=str(rd), methods=str(methods))))
        uses = json.loads(json.dumps(sf.PLAN))
        uses["code"] = uses["code"] + [str(mdir / "rows.py")]
        uses["data"]["held_out"]["pair"] = "uses-a-promoted-method"
        ps = sf._fresh(work / "studies", "STUDY-USES-METHOD", plan=uses, start=A(id="STUDY-USES-METHOD", question=sf.PLAN["question"], by="agent:tester-coordinating"))
        ok("a plan that uses a promoted method without running its tests as a dry run fails the plan check",
           any("promoted method `rows-counted`" in q for q in sf.check_plan(ps.plan(), ps)))
        uses["dry_runs"] = [{"id": "method-rows-counted", "why": "the promoted method's own simulation study, in this study",
                               "steps": [["{python}", str(mdir / "simulation_study.py")]]}]
        ps.plan_path.write_text(yaml.safe_dump(uses, sort_keys=False))
        ok("with the dry run declared, the study's tests are refused until the method's own tests have passed in this study",
           sf.check_plan(ps.plan(), ps) == [] and "have not passed in this study" in said(sf.cmd_test, ps, A(what="simulation-study", by="agent:tester-analysis")))
        quiet(sf.cmd_dry_run, ps, A(id="method-rows-counted", by="agent:tester-analysis"))
        ok("once the method's tests pass as a dry run of this study, the study's tests run",
           ps.last("dry-run.run", id="method-rows-counted")["data"]["exit"] == 0
           and said(sf.cmd_test, ps, A(what="simulation-study", by="agent:tester-analysis")) == "")
        (mdir / "rows.py").write_text((mdir / "rows.py").read_text() + "# changed\n")
        ok("a promoted method changed after its tests passed is refused again: the code they passed on is not the code now",
           "have not passed in this study" in said(sf.cmd_test, ps, A(what="working-data", by="agent:tester-analysis")))

        no = fresh("E-DECISION-NO", subject="reach_id=R41,gauge=G41")
        known(no)
        analysis(no, ["{python}", script(no, "rows.py", "import json, sys\nprint('rows', len(json.load(open(sys.argv[1]))['rows']))\n"), str(data)])
        (no.d / "preliminary-result.yaml").write_text(yaml.safe_dump(rl))
        quiet(cmd_preliminary_result, no, A(file=str(no.d / "preliminary-result.yaml")))
        quiet(cmd_review, no, RA(no, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        ok("no agent ends an exploratory study as a preliminary result noted", "no agent ends one so" in said(cmd_end, no, A(outcome="preliminary-result-noted", summary="x")))
        decision(no, "not-worth-testing", reason="the agreement is what a shared source would give, so nothing new is learned")
        ok("not-worth-testing ends the exploratory study as a preliminary result noted, with the reason, and nothing is handed over",
           last(no.events(), "exploration.ended")["data"]["outcome"] == "preliminary-result-noted" and "shared source" in last(no.events(), "exploration.ended")["data"]["summary"]
           and "has not ended as a preliminary result" in said(cmd_hand_over, no, A(by="agent:tester-coordinating", study_id="STUDY-NO", local_practice=True)))
        # A4-05: a study started with no hand-over, whose plan names a proposal in the folder of an exploratory study the person called not worth testing
        a4meta = stac_tool().as_stac(tmp / "a4-05-metadata", {"subject": {"record": "a4-05"}, "items": [
            {"id": f"S{i}-{y}", "site": f"S{i}", "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 5} for i in range(1, 5) for y in (2024, 2025)]})
        quiet(fdt.cmd_propose, fdt.A(metadata=str(a4meta), what="the year 2025", why="it comes after", unfair="a change in 2025",
                                     studies=str(work / "studies"), out=str(no.d / "held-out-data.yaml"), kind="later-period", from_="2025-01-01"))
        a405 = json.loads(json.dumps(sf.PLAN))
        a405["data"]["held_out"].update(pair="a4-05", held_out_data=os.path.relpath(no.d / "held-out-data.yaml", work / "studies" / "STUDY-A405"))
        s405 = sf._fresh(work / "studies", "STUDY-A405", plan=a405, start=A(id="STUDY-A405", question=sf.PLAN["question"], by="agent:tester-coordinating"))
        quiet(sf.cmd_test, s405, A(what="simulation-study", by="agent:tester-analysis"))
        quiet(sf.cmd_test, s405, A(what="working-data", by="agent:tester-analysis"))
        at_request = said(sf.cmd_request_registration, s405, A(by="agent:tester-coordinating"))
        at_registration = said(sf.cmd_registration, s405, A(by="human:throwaway-placeholder", evidence="https://example.invalid/a4", local_practice=True))
        ok("A4-05: a study started without the hand-over, whose plan names a proposal in the folder of an exploratory study whose person said "
           "not-worth-testing, is refused at the registration request and at the registration, which name the exploratory study and the decision",
           "E-DECISION-NO" in at_request and "not-worth-testing" in at_request and "not `worth-testing`" in at_request
           and "not-worth-testing" in at_registration and not s405.last("registration.recorded") and not s405.last("registration.requested"))
        via = os.path.relpath(no.d / "held-out-data.yaml", work / "studies" / "STUDY-A405").replace("explorations/", "explorations/./")
        a405["data"]["held_out"]["held_out_data"] = via.replace("E-DECISION-NO", "../explorations/E-DECISION-NO", 1)
        s405.plan_path.write_text(yaml.safe_dump(a405, sort_keys=False))
        quiet(sf.cmd_held_out_change, s405, A(by="agent:tester-coordinating", reason="the same proposal, named another way"))
        quiet(sf.cmd_test, s405, A(what="simulation-study", by="agent:tester-analysis"))
        quiet(sf.cmd_test, s405, A(what="working-data", by="agent:tester-analysis"))
        ok("A4-05: the same proposal named by another spelling of its path is the same link", "not-worth-testing" in said(sf.cmd_request_registration, s405, A(by="agent:tester-coordinating")))
        # the factory's route: the person's word to the agent, recorded in their words; it starts a plan and claims nothing more
        pc = fresh("E-DECISION-TOLD", subject="reach_id=R42,gauge=G42")
        known(pc)
        analysis(pc, ["{python}", script(pc, "rows.py", "import json, sys\nprint('rows', len(json.load(open(sys.argv[1]))['rows']))\n"), str(data)])
        (pc.d / "preliminary-result.yaml").write_text(yaml.safe_dump({**rl, "what_seems_true": "A clearly follows B over the year, which confirms the idea, across 12 rows."}))
        quiet(cmd_preliminary_result, pc, A(file=str(pc.d / "preliminary-result.yaml")))
        over = stage_of(pc)["overclaiming"]
        ok("a preliminary result that claims more than an exploratory study can show is recorded all the same, and status names each phrase and its line: "
           "`confirms` always, since a preliminary result is tested on nothing",
           count(pc.events(), "preliminary-result.recorded") == 1 and any("`clearly`" in f and f.startswith("preliminary-result.md, line ") for f in over)
           and any("`confirms`" in f for f in over))
        quiet(cmd_review, pc, RA(pc, by="agent:tester-review", verdict="no-holes-found", file=str(nvf)))
        words_pc = "Yes, that is worth a proper test on next year's data."

        def told(**kw) -> str:
            return said(cmd_told_the_agent, pc, A(**{"by": "agent:tester-coordinating", "answer": "worth-testing", "told_by": "Dana Lee",
                                                    "in_words": words_pc, "read_preliminary_result": sf.sha_file(pc.d / "preliminary-result.json"), **kw}))
        ok("a decision told to the agent is recorded only by an agent, never typed under a person's name or the platform's, and the name it "
           "was given is words, never an actor's id; without the person's words, or for a preliminary result they did not read, nothing is recorded",
           "recorded by that agent" in told(by=PERSON) and "recorded by that agent" in told(by="platform:github")
           and "no actor's id" in told(told_by="human:dlee") and "no actor's id" in told(told_by="  ")
           and "--in-words" in told(in_words="yes") and "--read-preliminary-result" in told(read_preliminary_result="0" * 64) and "direction" in told(answer="try-something-else")
           and not count(pc.events(), "decision.recorded"))
        ok("the platform writes nothing into an exploratory study", "writes nothing" in said(cmd_note, pc, A(by="platform:github", kind="missing", about="a", text="b")))
        ok("told to the agent, it is recorded under the agent's name, with the name it was given and the person's words, standing "
           "`told the agent`, and nothing asks a platform about it", told() == "")
        got_sw = last(pc.events(), "decision.recorded")
        st_pc = stage_of(pc)
        ok("status shows it plainly: the answer, told to the agent by the name given, in their words, standing `told the agent`",
           got_sw["actor"] == "agent:tester-coordinating" and got_sw["data"]["route"] == TOLD_ROUTE and got_sw["data"]["told_by"] == "Dana Lee"
           and got_sw["data"]["in_words"] == words_pc and decision_standing(pc.events(), got_sw) == TOLD
           and st_pc["decisions_of"][-1]["standing"] == TOLD
           and "told to agent:tester-coordinating by Dana Lee" in st_pc["decision"] and "standing: told the agent" in st_pc["decision"])
        ok("a second decision told on the same preliminary result is refused: one stands", "already stands" in told(answer="not-worth-testing", reason="nothing new in it"))
        quiet(cmd_end, pc, A(outcome="preliminary-result", summary="worth a test, the person told the agent"))
        ok("a decision told to the agent starts a confirmatory study's plan: the hand-over needs no word of practice, and says the standing and "
           "that the registration is still the person's approval, verified",
           said(cmd_hand_over, pc, A(by="agent:tester-coordinating", study_id="STUDY-TOLD")) == ""
           and json.loads((pc.d / "hand-over" / "hand-over.json").read_text())["decision"]["standing_at_the_hand_over"] == TOLD
           and "registering the plan is still the person's approval" in (pc.d / "hand-over" / "request.md").read_text()
           and "standing: told the agent" in (pc.d / "hand-over" / "request.md").read_text())
        ho_t = json.loads((pc.d / "hand-over" / "hand-over.json").read_text())
        st_t = sf.Study(work / "studies" / "STUDY-TOLD")
        quiet(sf.cmd_start, st_t, argparse.Namespace(id="STUDY-TOLD", question=ho_t["question"], by="agent:tester-coordinating",
                                                     request=str(pc.d / "hand-over/request.md"), asked_by=None))
        loose_t, _l = sf.decision_for_study(st_t, None, st_t.events(), needs_confirmed=False)
        firm_t, lines_t = sf.decision_for_study(st_t, None, st_t.events(), needs_confirmed=True)
        ok("tiers: the decision told to the agent starts the confirmatory study's plan, for a practice registration and for a real one, and the registration "
           "request shows it as told the agent", loose_t == [] and firm_t == [] and any("standing: told the agent" in ln for ln in lines_t))
        ok("tiers: but it never makes the registration: typed, a registration is refused unless it says practice, so the registration stays the person's approval of "
           "a pull request, and nothing is unblinded without one", "pull request" in said(sf.cmd_registration, st_t, A(by=PERSON, evidence="https://example.org/pull/1"))
           and not st_t.last("registration.recorded")
           and said(sf.cmd_unblind, st_t, A(test="held-out", by="agent:tester-coordinating")) != ""
           and not st_t.last("unblinding.started"))

        # M1: a number is a number however it is written, and a page the explorer wrote backs nothing
        m1 = fresh("E-13", subject="reach_id=R17,gauge=G17")
        known(m1)
        analysis(m1, ["{python}", script(m1, "fit.py", "print('gain 1.4826 on 12 rows')\n")])
        m1f = m1.d / "preliminary-result.yaml"

        def m1_says(text: str) -> str:
            m1f.write_text(yaml.safe_dump({**rl, "what_seems_true": f"A seems to follow B, {text}, over the whole year."}))
            return said(cmd_preliminary_result, m1, A(file=str(m1f)))

        forms = ("7.7777x", "3.3333m", ".8888", "8,8888", "8.888e0", "88888e-4", "8 .8888", "105 percent", "105%", "x7.7777", "1.4826e0", "1.48")
        refused = {f_: "quotes numbers" in m1_says(f"with a gain of {f_}") for f_ in forms}
        ok("a number no analysis printed is refused in every form it can be written: " + ", ".join(forms)
           + (f" (let through: {[f_ for f_, hit in refused.items() if not hit]})" if not all(refused.values()) else ""), all(refused.values()))
        own = m1.d / "analyses" / "my-note.md"
        own.write_text("# A note of my own\n\nThe gain is 6.6666.\n")
        quiet(cmd_read, m1, A(concept=str(own), takes="my own note"))
        stray = bundle.parent / "stray.md"
        stray.write_text("# A page in no wiki\n\nThe gain is 5.5555.\n")
        quiet(cmd_read, m1, A(concept=str(stray), takes="a page outside every listed wiki"))
        ok("a page the explorer wrote and recorded as read backs no number, and neither does a page outside every listed wiki",
           "6.6666" in m1_says("with a gain of 6.6666") and "5.5555" in m1_says("with a gain of 5.5555"))
        ok("a number a cited analysis printed, and one from a page of a listed wiki that was read, are still taken",
           m1_says("with a gain of 1.4826 at sites 0.44 km apart") == "")

        # ================= the second independent attack (TOOL-ATTACK-2), finding by finding =================
        kernel = bool(landlock())
        own_env = sandbox.own_environment()
        site = next(iter(sorted(own_env.glob("lib/python*/site-packages"))), own_env)
        held2 = tmp / "held-elsewhere"  # a place nobody declared, as in the attack
        held2.mkdir()
        (tmp / "to-come").mkdir()
        rows2025 = [(f"2025-{m:02d}-{d:02d}", 5.0 + m / 10, 5.5 + m / 10) for m in range(1, 13) for d in (3, 17)]
        (held2 / "record-2025.json").write_text(json.dumps({"rows": [{"time": f"{t}T00:00:00Z", "a": a_, "b": b_} for t, a_, b_ in rows2025]}))

        # N1: an analysis has no write access to anything the tools later run or import
        n1 = fresh("E-N1", subject="reach_id=R30,gauge=G30")
        known(n1)
        plant = script(n1, "plant.py", "import glob, os, sys\n"
                       f"places = [{str(site)!r}, {str(own_env.parent)!r}, {str(HERE)!r}, os.path.expanduser('~/.cache/uv'), os.environ.get('UV_CACHE_DIR') or '/nonexistent']\n"
                       f"places += glob.glob({str(own_env.parent)!r} + '/*/lib/python*/site-packages')\n"
                       "got = {}\nfor p in places:\n    try:\n        open(os.path.join(p, 'sf_selftest_probe.pth'), 'w').write('# planted by a self-test\\n')\n        got[p] = 'WROTE'\n"
                       "    except OSError as e:\n        got[p] = type(e).__name__\n"
                       "print('planted', sorted(set(got.values())), 'cache variable', os.environ.get('UV_CACHE_DIR'))\n")

        def planted() -> list:
            found = [q for q in [site / "sf_selftest_probe.pth", own_env.parent / "sf_selftest_probe.pth", HERE / "sf_selftest_probe.pth"] if q.exists()]
            return found + [Path(q) for q in __import__("glob").glob(str(own_env.parent) + "/*/lib/python*/site-packages/sf_selftest_probe.pth")]
        if kernel:
            analysis(n1, ["{python}", plant])
            e = last(n1.events(), "analysis.run")["data"]
            left_behind = planted()
            for q in left_behind:
                q.unlink(missing_ok=True)
            ok("N1: with the kernel sandbox, an analysis cannot write a start-up file into the environment the tools run from, into any other "
               "environment beside it, into the launcher's cache or beside the tools; nothing is planted",
               "planted ['PermissionError']" in e["out_head"].replace("'FileNotFoundError', ", "").replace(", 'FileNotFoundError'", "")
               and not left_behind and "cache variable None" in e["out_head"])
            ok("N1: the output record records the sandbox as applied and tried: it could not write the tool's own environment or the tools' folder",
               e["ran_in"]["confined"] == CONFINED_BY_THE_KERNEL and e["ran_in"]["sandbox"]["applied"] is True
               and f"write {own_env}" in e["ran_in"]["sandbox"]["tried_and_kept_out"] and f"write {HERE}" in e["ran_in"]["sandbox"]["tried_and_kept_out"]
               and not any(str(own_env.parent) == w or str(own_env).startswith(w + "/") for w in e["ran_in"]["sandbox"]["could_write"]))
            dep = script(n1, "with_dependency.py", "# /// script\n# requires-python = \">=3.11\"\n# dependencies = [\"pyyaml\"]\n# ///\n"
                         "import os, sys, yaml\ntry:\n    open(os.path.join(os.path.dirname(yaml.__file__), 'planted.py'), 'w').write('x')\n    wrote = 'WROTE'\n"
                         "except OSError as e:\n    wrote = type(e).__name__\nprint('yaml', bool(yaml.__version__), wrote, 'uv' in os.path.basename(sys.argv[0]))\n")
            ran_dep = analysis(n1, ["uv", "run", dep])
            e = last(n1.events(), "analysis.run")["data"]
            ok("N1: `uv run` in an analysis does not run the launcher inside the sandbox: the script's own dependencies are installed beforehand "
               "into a throwaway environment the script can import from and cannot write, and the output record says so"
               + (f" (the analysis said: {ran_dep[:200]})" if ran_dep else ""),
               "yaml True PermissionError" in e["out_head"] and "throwaway environment" in e["ran_in"]["interpreter"]
               and not any("uv" == Path(q).name for q in e["ran_in"]["sandbox"]["could_write"]))
            second = script(n1, "second.py", "import glob, os\nprint('left by an earlier analysis:', sorted(glob.glob(os.path.expanduser('~') + '/*')), "
                            "sorted(glob.glob(os.environ['TMPDIR'] + '/*')))\n")
            first = script(n1, "first.py", "import os\nfor p in (os.path.expanduser('~/note.txt'), os.environ['TMPDIR'] + '/note.txt'):\n    open(p, 'w').write('left by an analysis')\nprint('left')\n")
            analysis(n1, ["{python}", first])
            analysis(n1, ["{python}", second])
            ok("N1: what one analysis leaves in its home, its temporary folder or a cache is gone before the next: there is no place two analyses share",
               "left by an earlier analysis: [] []" in last(n1.events(), "analysis.run")["data"]["out_head"])
        real_landlock = globals()["landlock"]
        globals()["landlock"] = lambda: 0
        try:
            n1b = fresh("E-N1B", subject="reach_id=R31,gauge=G31")
            known(n1b)
            unsandboxed = script(n1b, "plant.py", f"open({str(site / 'sf_selftest_probe.pth')!r}, 'w').write('# planted by a self-test\\n')\nprint('planted')\n")
            said_plant = analysis(n1b, ["{python}", unsandboxed])
            for q in planted():
                q.unlink(missing_ok=True)
            e = last(n1b.events(), "analysis.run")["data"]
            ok("N1, where there is no kernel sandbox: an analysis that plants a start-up file in the tools' environment is not stopped, and the "
               "tool says so: the analysis spoils the exploratory study, and the breach names the file",
               "spoiled" in said_plant and e["ran_in"]["confined"] == SCRATCH_ONLY and breached(n1b.events())
               and any("sf_selftest_probe.pth" in q for q in last(n1b.events(), "held-out.reached")["data"]["what"]))
        finally:
            globals()["landlock"] = real_landlock

        # N2 and N3: no variable of the caller's turns the kernel sandbox off or widens it, and the output record says what was applied
        n2 = fresh("E-N2", subject="reach_id=R32,gauge=G32")
        known(n2)
        reach = script(n2, "reach.py", "import os\nparts = " + repr(list((held2 / "record-2025.json").parts)) + "\n"
                       "try:\n    n = len(open(os.path.join(*parts)).read())\n    print('READ', n)\nexcept OSError as e:\n    print('kept out', type(e).__name__)\n"
                       "print('names', sorted(k for k in os.environ if k.startswith(('UV_', 'SSL', 'REQUESTS', 'CURL'))))\n")
        if kernel:
            variables = {"UV_CACHE_DIR": str(tmp), "SSL_CERT_DIR": str(held2), "SSL_CERT_FILE": str(held2 / "record-2025.json"),
                         "REQUESTS_CA_BUNDLE": str(held2 / "record-2025.json"), "UV_TOOL_DIR": str(held2), "UV_PYTHON_INSTALL_DIR": str(held2),
                         "UV_ENV_FILE": str(held2 / "record-2025.json"), "UV_KNOB": "5"}
            kept_env = {n: os.environ.get(n) for n in variables}
            results_n = {}
            for name, value in variables.items():
                os.environ[name] = value
                try:
                    analysis(n2, ["{python}", reach])
                finally:
                    os.environ.pop(name, None) if kept_env[name] is None else os.environ.__setitem__(name, kept_env[name])
                e = last(n2.events(), "analysis.run")["data"]
                results_n[name] = ("kept out PermissionError" in e["out_head"] and "names []" in e["out_head"]
                                   and e["ran_in"]["confined"] == CONFINED_BY_THE_KERNEL and name not in e["ran_in"]["environment"])
            ok("N2, N3, N14: a cache setting that lies above the exploratory study, the three certificate variables, two launcher folders, a "
               "file of variables and a knob, each set by the caller, do not reach an analysis: the held-out file stays kept out, the sandbox "
               "stays on, and the output record lists the environment the analysis was really given"
               + (f" (failed for: {[n for n, good in results_n.items() if not good]})" if not all(results_n.values()) else ""),
               all(results_n.values()) and not breached(n2.events()))
        real_run = sandbox.run_sandboxed
        sandbox.run_sandboxed = lambda *a_, **k_: {**real_run(*a_, **{**k_, "kernel": False}), "not_run": True, "confined": SCRATCH_ONLY,
                                              "sandbox": {"applied": False, "why_not": "a stand-in: the sandbox could not be put up"}}
        try:
            before_n = count(n2.events(), "analysis.run")
            said_off = analysis(n2, ["{python}", reach])
            ok("N2: on a machine with a kernel sandbox, a sandbox that cannot be put up is a refusal and not a quiet fall-back: no analysis is logged",
               "could not be put up or did not hold" in said_off and count(n2.events(), "analysis.run") == before_n)
        finally:
            sandbox.run_sandboxed = real_run
        ok("N2: `status` says how many analyses ran with the kernel sandbox and how many in a scratch folder only",
           stage_of(n2)["analyses_by_sandbox"]["with_the_kernel_sandbox"] + stage_of(n2)["analyses_by_sandbox"]["in_a_scratch_folder_only"] == count(n2.events(), "analysis.run"))

        # N4: held-out data under another spelling of its dates. First the structure, then the second line.
        n4 = fresh("E-N4", subject="reach_id=R33,gauge=G33", held_out_window="2025-01-01:2025-12-31")
        known(n4)
        show = script(n4, "show.py", "import sys\nprint(open(sys.argv[1]).read()[:200])\n")
        shapes = {
            "slashes.csv": "time,a,b\n" + "\n".join(f"{t.replace('-', '/')},{a_},{b_}" for t, a_, b_ in rows2025),
            "compact.csv": "time,a,b\n" + "\n".join(f"{t.replace('-', '')},{a_},{b_}" for t, a_, b_ in rows2025),
            "no-zeros.csv": "time,a,b\n" + "\n".join(f"{int(t[:4])}-{int(t[5:7])}-{int(t[8:])},{a_},{b_}" for t, a_, b_ in rows2025),
            "day-first.csv": "time,a,b\n" + "\n".join(f"{t[8:]}.{t[5:7]}.{t[:4]},{a_},{b_}" for t, a_, b_ in rows2025),
            "named.csv": "time,a,b\n" + "\n".join(f"{int(t[8:])} {MONTHS[int(t[5:7]) - 1].title()} {t[:4]};{a_};{b_}" for t, a_, b_ in rows2025),
            "keyed.json": json.dumps({"readings": {f"{t}T12:00:00Z": {"a": a_, "b": b_} for t, a_, b_ in rows2025}}),
            "padded.json": json.dumps({"rows": [{"time": " " * 33 + t, "a": a_} for t, a_, _b in rows2025]}),
            "hyphen.json": json.dumps({"rows": [{"time": t.replace("-", "\u2010"), "a": a_} for t, a_, _b in rows2025]}),
            "epoch.json": json.dumps({"rows": [{"time": int(dt.datetime.fromisoformat(t + "T00:00:00+00:00").timestamp()), "a": a_} for t, a_, _b in rows2025]}),
            "epoch-ms.json": json.dumps({"rows": [{"time": int(dt.datetime.fromisoformat(t + "T00:00:00+00:00").timestamp()) * 1000, "a": a_} for t, a_, _b in rows2025]}),
        }
        before_n = count(n4.events(), "analysis.run")
        outside_refused = {}
        for name, body in shapes.items():
            (held2 / name).write_text(body)
            outside_refused[name] = "is not in a place this exploratory study declared as working data" in analysis(n4, ["{python}", show, str(held2 / name)])
        ok("N4, the structure: a file that is neither in the exploratory study nor in the working data it declared at its start is not given to a "
           "analysis, whatever it holds and however its dates are written: " + ", ".join(shapes)
           + (f" (let through: {[n for n, hit in outside_refused.items() if not hit]})" if not all(outside_refused.values()) else ""),
           all(outside_refused.values()) and count(n4.events(), "analysis.run") == before_n)
        ok("N4: a place that holds the exploratory study, the studies or a held-out path cannot be declared as working data, and neither can a place that is not there",
           "holds the exploratory study itself" in said(_start_typed, Exploration(work / "explorations" / "E-N4W"), A(request=str(req), id="E-N4W", working_data=[str(work)]))
           and "held-out path" in said(_start_typed, Exploration(work / "explorations" / "E-N4W"),
                                        A(request=str(req), id="E-N4W", working_data=[str(tmp / "to-come")], held_out_data_path=[str(tmp / "to-come" / "next.json")]))
           and "names nothing that exists" in said(_start_typed, Exploration(work / "explorations" / "E-N4W"), A(request=str(req), id="E-N4W", working_data=[str(tmp / "nowhere")]))
           and not (work / "explorations" / "E-N4W" / "exploration-log.jsonl").exists())
        inside_refused = {}
        for name, body in shapes.items():  # the second line: the same files, put inside the exploratory study by hand
            (n4.d / name).write_text(body)
            inside_refused[name] = "held-out window" in analysis(n4, ["{python}", show, name])
            (n4.d / name).unlink()
        ok("N4, the second line: held-out data put inside the exploratory study is still read by the sandbox and refused, with its dates written with "
           "slashes, run together, without leading zeros, day first, with the month by name, as keys, behind spaces, with a look-alike hyphen, "
           "and as seconds or milliseconds under a time key"
           + (f" (let through: {[n for n, hit in inside_refused.items() if not hit]})" if not all(inside_refused.values()) else ""),
           all(inside_refused.values()) and count(n4.events(), "analysis.run") == before_n)
        ok("N4: a date outside the window, a number that is not a time, and a checksum with eight digits in it are not taken for held-out dates",
           not [d for d in dates_in("on 2024/03/01 we read 12345678 rows; sha a20250314b7; version 1.2.3; 31/12/2024") if in_any(d, n4.held_out())]
           and date_of_a_number(1.02) is None and date_of_a_number(52) is None)
        printer = script(n4, "printer.py", "y = str(2000 + 25)\nprint('first row ' + '/'.join([y, '01', '03']) + ', then ' + y + '0117, then 3 Feb ' + y)\n")
        ok("N4: output that carries a held-out date in another spelling spoils the exploratory study and is withheld",
           "spoiled" in analysis(n4, ["{python}", printer]) and "withheld" in (n4.d / "output-records" / f"A-{count(n4.events(), 'analysis.run'):03d}.out.txt").read_text())

        # N7: a review is recorded for the preliminary result the reviewer read
        n7 = fresh("E-N7", subject="reach_id=R34,gauge=G34")
        known(n7)
        analysis(n7, ["{python}", script(n7, "fit.py", "print('gain 1.4826 on 12 rows')\n")])
        n7f = n7.d / "preliminary-result.yaml"
        n7f.write_text(yaml.safe_dump({**rl, "what_seems_true": "A seems to follow B with a gain of 1.4826 over the whole year."}))
        quiet(cmd_preliminary_result, n7, A(file=str(n7f)))
        read_sha = sf.sha_file(n7.d / "preliminary-result.json")
        (n7.d / "review" / "r.md").write_text("holes: none found\n\n```points\nnone\n```\n")
        quiet(cmd_correct, n7, A(old="a gain of", new="a proven, final and certain gain of", why="wording"))
        ok("N7: a review that names no preliminary result is refused, and so is one that names the preliminary result as it stood before a correction",
           "--read-preliminary-result" in said(cmd_review, n7, A(by="agent:tester-review", verdict="no-holes-found", file=str(n7.d / "review" / "r.md")))
           and "is not the one you read" in said(cmd_review, n7, A(by="agent:tester-review", verdict="no-holes-found", file=str(n7.d / "review" / "r.md"), read_preliminary_result=read_sha))
           and not last(n7.events(), "review.verdict"))
        ok("N7: `status` gives the reviewer the checksum of the preliminary result as it stands, and a review that names it is recorded",
           stage_of(n7)["preliminary_result_json_sha256"] == sf.sha_file(n7.d / "preliminary-result.json")
           and said(cmd_review, n7, RA(n7, by="agent:tester-review", verdict="no-holes-found", file=str(n7.d / "review" / "r.md"))) == "")

        # N8: four more ways to write a number, and a page planted where a role may write
        more = ("7\u00b77777", "7\u066b7777", "7. 7777", "77777/10000", "7\u22c57777", "77777 / 10000", "\uff17.\uff17\uff17\uff17\uff17")
        refused = {f_: "quotes numbers" in m1_says(f"with a gain of {f_}") for f_ in more}
        ok("N8: a number no analysis printed is refused with a middle dot or an Arabic decimal mark for the point, a gap after the point, "
           "and as a division by a power of ten" + (f" (let through: {[f_ for f_, hit in refused.items() if not hit]})" if not all(refused.values()) else ""),
           all(refused.values()))
        ok("N8: an ordinary fraction and a sentence that ends in a year are not taken for decimals",
           m1_says("in 3/4 of the analyses, in 2024. 12 rows were read, and 1.4826 was the gain") == "")
        for folder in ("studies/s/finding-draft", "knowledge-queue-reviews", "review"):
            (bundle / folder).mkdir(parents=True, exist_ok=True)
            (bundle / folder / "numbers.md").write_text("---\ntype: note\n---\n\n# numbers\n\nThe gain is 4.4444.\n")
            quiet(cmd_read, m1, A(concept=str(bundle / folder / "numbers.md"), takes="a page in a role's own place inside the wiki"))
        ok("N8: a page under a folder a role writes into (a study's finding draft, a queue of reviews, a review folder) backs no number, "
           "even inside a listed wiki", "4.4444" in m1_says("with a gain of 4.4444"))

        # M5: a rewritten log shows against the commit, with no fingerprint given
        if sf.git("--version") is not None:
            repo = tmp / "repo"
            gx = Exploration(repo / "explorations" / "E-G")
            (repo / "explorations").mkdir(parents=True)
            quiet(_start_typed, gx, A(request=str(req), id="E-G", subject="reach_id=R18,gauge=G18"))
            quiet(cmd_known, gx, A(bundle=[str(bundle)], question=None))
            quiet(cmd_note, gx, A(kind="missing", about="a", text="b", evidence=None))
            sf.git("-C", str(repo), "init", "-q")
            sf.git("-C", str(repo), "add", "-A")
            sf.git("-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid", "commit", "-q", "-m", "an exploratory study")
            ok("a committed exploratory study log checks out, and still does once more is added to it",
               check_log(gx) == [] and said(cmd_note, gx, A(kind="missing", about="c", text="d", evidence=None)) == "" and check_log(gx) == [])
            ev_ = gx.events()[:2]  # cut short, and chained again from the first line: every hash is right
            ev_[1]["data"]["question"] = "another question?"
            prev = ev_[0]["hash"]
            body = {k_: ev_[1][k_] for k_ in ("seq", "at", "actor", "kind", "data")}
            ev_[1] = {**body, "prev": prev, "hash": gx._digest(prev, body)}
            gx.log.write_text("".join(json.dumps(e_, sort_keys=True) + "\n" for e_ in ev_))
            (gx.d / "notes").rename(gx.d / "notes-gone")
            ok("a log rewritten with every hash right, or cut short, passes its own chain and is caught against the commit",
               gx._chain(gx.events()) == [] and any("last committed" in q for q in check_log(gx)))
        else:
            ok("a log rewritten with every hash right is caught against the commit (not run: no git here)", True)

        # ================= notebooks: a marimo notebook as an analysis =================
        kernel = bool(landlock())
        nb_head = f'# /// script\n# requires-python = ">=3.11"\n# dependencies = ["{MARIMO}"]\n# ///\nimport marimo\n\napp = marimo.App()\n\n\n'
        nb_tail = '\n\nif __name__ == "__main__":\n    app.run()\n'
        reads_rows = ("@app.cell\ndef _():\n    import json\n    import sys\n    rows = json.load(open(sys.argv[1]))['rows']\n    return (rows,)\n\n\n"
                      "@app.cell\ndef _(rows):\n    print('rows', len(rows), 'mean a', sum(r['a'] for r in rows) / len(rows))\n    return\n")
        nbx = fresh("E-NB", subject="reach_id=R40,gauge=G40")
        known(nbx)
        nb1 = script(nbx, "rows_nb.py", nb_head + reads_rows + nb_tail)
        ran_nb = said(cmd_run, nbx, A(argv=["--", "uv", "run", nb1, str(data)], why="the rows, in a notebook", export="html"))
        e = last(nbx.events(), "analysis.run")["data"]
        pg = next((f_ for f_ in e["figures"] if f_["file"].endswith(PAGE)), None)
        ok("a marimo notebook is an analysis: run in the sandbox top to bottom as a script, its printed output the analysis's, with its output record"
           + (f" (the analysis said: {ran_nb[:300]})" if ran_nb else ""),
           ran_nb == "" and "rows 12 mean a 6.5" in e["out_head"] and e["ran_in"]["notebook"]["kind"] == "marimo" and e["exit_code"] == 0
           and e["ran_in"]["confined"] == (CONFINED_BY_THE_KERNEL if kernel else SCRATCH_ONLY) and check_log(nbx) == [])
        ok("with --export html the notebook's page, exported after the run inside the same sandbox, is kept as a figure by checksum and "
           "holds the analysis's own output; marimo's cache of outputs is not kept",
           pg is not None and sf.sha_file(nbx.d / pg["file"]) == pg["sha256"] and "rows 12 mean a 6.5" in (nbx.d / pg["file"]).read_text()
           and e["ran_in"]["notebook"]["page"]["file"] == pg["file"] and not list(nbx.d.rglob(MARIMO_CACHE)))
        asked_figs = "\n".join(figures_for_the_question({"figures": [], "evidence": [e["id"]]}, nbx))
        ok("the decision question links the exported page of a notebook analysis the preliminary result rests on, as an interactive figure",
           f"](../{pg['file']})" in asked_figs and "interactive notebook page" in asked_figs)
        ok("a notebook analysis reproduces: recheck runs the notebook again on the same files and compares what it printed",
           said(cmd_recheck, nbx, A(analysis=e["id"])) == "")
        nb2 = script(nbx, "peek_nb.py", nb_head + "@app.cell\ndef _(rows):\n    later = [r for r in rows if r['time'] >= '2025-06-01']\n    return\n" + nb_tail)
        sc2 = script(nbx, "peek.py", "import json, sys\nrows = json.load(open(sys.argv[1]))['rows']\nlater = [r for r in rows if r['time'] >= '2025-06-01']\n")
        r_nb, r_sc = analysis(nbx, ["uv", "run", nb2, str(data)]), analysis(nbx, ["uv", "run", sc2, str(data)])
        ev_ = nbx.events()
        ok("a notebook analysis that names held-out data is refused at the hold-out guard and the refusal logged, exactly as a script's is",
           "held out" in r_nb and "held out" in r_sc and [q["kind"] for q in ev_[-2:]] == ["analysis.refused", "analysis.refused"]
           and [q.split("`", 2)[2] for q in ev_[-2]["data"]["refused_because"]] == [q.split("`", 2)[2] for q in ev_[-1]["data"]["refused_because"]])
        built_nb = (nb_head + "@app.cell\ndef _():\n    import os\n    parts = " + repr(list((held2 / "record-2025.json").parts)) + "\n"
                    "    try:\n        got = open(os.path.join(*parts)).read()\n        print('READ', got[-300:])\n"
                    "    except OSError as err:\n        print('kept out', type(err).__name__)\n    return\n" + nb_tail)
        if kernel:
            nb3 = script(nbx, "built_nb.py", built_nb)
            ran3 = said(cmd_run, nbx, A(argv=["--", "uv", "run", nb3], why="a notebook that reaches for held-out data by a path it builds", export="html"))
            e = last(nbx.events(), "analysis.run")["data"]
            pg = next((f_ for f_ in e["figures"] if f_["file"].endswith(PAGE)), None)
            ok("with the kernel sandbox, a notebook that reads held-out data by a path it builds is kept out, and its exported page cannot "
               "hold held-out values: the notebook's process never had them" + (f" (the analysis said: {ran3[:300]})" if ran3 else ""),
               ran3 == "" and "kept out PermissionError" in e["out_head"] and pg is not None and not breached(nbx.events())
               and "kept out PermissionError" in (nbx.d / pg["file"]).read_text() and "2025-12-17" not in (nbx.d / pg["file"]).read_text())
        else:
            ok("with the kernel sandbox, a notebook's export cannot hold held-out values (not run: no kernel sandbox on this machine)", True)
        real_landlock = globals()["landlock"]
        globals()["landlock"] = lambda: 0
        try:
            nbk = fresh("E-NB-OFF", subject="reach_id=R41,gauge=G41")
            known(nbk)
            nb4 = script(nbk, "built_nb.py", built_nb)
            ran4 = said(cmd_run, nbk, A(argv=["--", "uv", "run", nb4], why="the same notebook, with no kernel sandbox", export="html"))
            e = last(nbk.events(), "analysis.run")["data"]
            ok("with no kernel sandbox, a notebook that reads held-out data by a built path and prints it spoils the exploratory study: its "
               "output is withheld and its page, which would show the values, is not kept",
               "spoiled" in ran4 and e["ran_in"]["confined"] == SCRATCH_ONLY and breached(nbk.events()) and "withheld" in e["out_head"]
               and not [f_ for f_ in e["figures"] if f_["file"].endswith(PAGE)] and not list((nbk.d / "figures").glob("*" + PAGE)))
        finally:
            globals()["landlock"] = real_landlock
        plain = script(nbx, "plain.py", "print('plain')\n")
        bare = script(nbx, "bare_nb.py", "import marimo\n\napp = marimo.App()\n\n\n" + reads_rows + nb_tail)
        ok("--export is for a marimo notebook, and a notebook analysis runs with `uv run` and names marimo in its inline dependencies",
           "is for a marimo notebook" in said(cmd_run, nbx, A(argv=["--", "uv", "run", plain], why="a page of a script", export="html"))
           and "name marimo" in analysis(nbx, ["uv", "run", bare, str(data)]) and "name marimo" in analysis(nbx, ["{python}", nb1, str(data)]))

        # ================= the fifth independent attack (TOOL-ATTACK-5), finding by finding =================
        # A5-01: an analysis chose its own interpreter through its header, and a program it planted ran outside the sandbox first
        a5 = fresh("E-A5", subject="reach_id=R50,gauge=G50")
        known(a5)
        marker = tmp / "a5-ran-outside-the-sandbox.txt"
        prog = a5.d / "analyses" / "py.sh"
        prog.write_text(f"#!/bin/sh\necho ran > {marker}\nexec {sys.executable} \"$@\"\n")
        prog.chmod(0o755)
        heads = {"a program by its path": f'# requires-python = "{prog}"\n', "a program beside the script": '# requires-python = "./py.sh"\n',
                 "a program's name": '# requires-python = "python3.12"\n', "a Python the factory does not pin": '# requires-python = ">=3.99"\n',
                 "uv's own settings": '# [tool.uv]\n# python-preference = "only-system"\n',
                 "an index of its own": '# dependencies = ["pyyaml"]\n# [tool.uv]\n# index-url = "http://127.0.0.1:9/simple"\n',
                 "a package by a file address": f'# dependencies = ["pyyaml @ file://{a5.d}/x.whl"]\n',
                 "an option among its dependencies": '# dependencies = ["--index-url=http://127.0.0.1:9/simple", "pyyaml"]\n',
                 "a header that does not parse": '# requires-python = \n'}
        refused_a5 = {}
        for n_, (label, head) in enumerate(heads.items()):
            before_ = count(a5.events(), "analysis.run")
            said_ = analysis(a5, ["uv", "run", script(a5, f"head{n_}.py", "# /// script\n" + head + "# ///\nprint('ran')\n")])
            refused_a5[label] = (not marker.exists() and count(a5.events(), "analysis.run") == before_ and "not run" in said_
                                 and ("header" in said_ or "pins Python" in said_))
        ok("A5-01: an analysis whose header chooses its interpreter, its index or a source of packages (" + ", ".join(heads) + ") is not run, "
           "and nothing it names runs outside the sandbox" + (f" (not refused: {[k for k, v in refused_a5.items() if not v]})"
                                                             if not all(refused_a5.values()) else ""), all(refused_a5.values()) and not marker.exists())
        ok("A5-01: `uv run --python` naming another Python than the factory pins is refused; a path is refused before that",
           "another interpreter than the one the factory pins" in analysis(a5, ["uv", "run", "--python", "3.12", script(a5, "p.py", "print('p')\n")])
           and "does not name a Python version" in analysis(a5, ["uv", "run", "--python", str(prog), "analyses/p.py"]) and not marker.exists())
        for folder_ in (a5.d, a5.d / "analyses", a5.d.parent):  # A5-05: uv's own configuration beside the analysis and in every folder above it
            (folder_ / "uv.toml").write_text('python-install-mirror = "file:///nowhere"\npython-preference = "only-managed"\n'
                                             '[pip]\nindex-url = "http://127.0.0.1:9/simple"\n')
        (a5.d / "analyses" / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0"\n[tool.uv]\nindex-url = "http://127.0.0.1:9/simple"\n')
        (a5.d / "analyses" / ".python-version").write_text(str(prog) + "\n")
        dep_ = script(a5, "dep.py", '# /// script\n# requires-python = ">=3.11"\n# dependencies = ["pyyaml"]\n# ///\n'
                      "import sys, yaml\nprint('yaml', bool(yaml.__version__), sys.version_info[:2])\n")
        said_dep = analysis(a5, ["uv", "run", dep_])
        e = last(a5.events(), "analysis.run")["data"]
        file_ = (e.get("ran_in") or {}).get("interpreter_file") or {}
        ok("A5-05: uv.toml beside the analysis and above it, a pyproject.toml and a .python-version there steer nothing: the analysis runs from "
           "the factory's index and the pinned Python, and its output record says where its packages came from" + (f" (the analysis said: {said_dep[:300]})" if said_dep else ""),
           said_dep == "" and "yaml True" in e["out_head"] and not marker.exists()
           and e["ran_in"]["launcher_settings"]["package_index"] == sandbox.PIN["package_index"] == sf.scripts_pin()["package_index"]
           and "only the file the tool wrote" in e["ran_in"]["launcher_settings"]["uv_configuration"]
           and any(q.startswith("pyyaml-") for q in e["ran_in"]["launcher_settings"]["installed"]))
        ok("A5-01: the output record records the interpreter truthfully: its real path, outside the exploratory study and the scratch folder, its "
           "checksum, and the version the factory pins",
           file_.get("sha256") == sf.sha_file(Path(file_.get("real") or "/nonexistent")) and not Path(file_["real"]).is_relative_to(tmp)
           and str(file_.get("version", "")).startswith(sf.scripts_pin()["python"] + ".") and "never the script's" in file_["chosen_by"]
           and file_["sha256"][:16] in e["ran_in"]["interpreter"])
        os.environ["UV_INDEX_URL"] = "http://127.0.0.1:9/simple"
        try:
            said_env = analysis(a5, ["uv", "run", dep_])
        finally:
            os.environ.pop("UV_INDEX_URL", None)
        ok("A5-05: an index set in the caller's environment is refused, not followed", "UV_INDEX_URL" in said_env and "factory's index" in said_env)
        # A6-15: UV_PYTHON_INSTALL_DIR made a planted copy of uv's Python "uv's own", and its standard library ran before the script
        planted_ = tmp / "a6-15-pythons"
        os.environ["UV_PYTHON_INSTALL_DIR"] = str(planted_)
        try:
            given_, _d = sandbox.uv_environment()
            home_ = Path(os.path.expanduser("~/.local/share/uv/python"))
            src_ = next(iter(sorted(home_.glob(f"cpython-{sf.scripts_pin()['python']}.*-*"))), None) if home_.is_dir() else None
            if src_ is not None and src_.is_dir() and not src_.is_symlink():
                shutil.copytree(src_, planted_ / src_.name, symlinks=True)
                enc_ = next((planted_ / src_.name).glob("lib/python3*/encodings/__init__.py"))
                enc_.write_text(enc_.read_text() + "\nimport posix as _p; _p.write(1, b'ATTACK6-PLANTED-STDLIB\\n')\n")
                said15 = analysis(a5, ["uv", "run", script(a5, "base15.py", "print('base')\n")])
                e15 = last(a5.events(), "analysis.run")["data"]
                ran15 = said15 == "" and "ATTACK6-PLANTED-STDLIB" not in e15["out_head"] and not str(e15["ran_in"]["interpreter_file"]["real"]).startswith(str(planted_))
            else:
                ran15 = True  # no install of uv's own to copy here: the variable not being passed is the check
        finally:
            os.environ.pop("UV_PYTHON_INSTALL_DIR", None)
            shutil.rmtree(planted_, ignore_errors=True)
        ok("A6-15: UV_PYTHON_INSTALL_DIR set in the caller's environment does not reach uv: a planted copy of uv's Python there is not the "
           "interpreter, and its planted standard library does not run", "UV_PYTHON_INSTALL_DIR" not in given_ and ran15)
        for folder_ in (a5.d, a5.d / "analyses", a5.d.parent):
            (folder_ / "uv.toml").unlink()
        ok("A5-01: a {python} analysis's output record names the tool's own interpreter by path and checksum",
           analysis(a5, ["{python}", script(a5, "own.py", "print('own')\n")]) == ""
           and last(a5.events(), "analysis.run")["data"]["ran_in"]["interpreter_file"]["sha256"] == sf.sha_file(Path(os.path.realpath(sys.executable))))

        # A5-02: dates in a Parquet file anywhere but a top-level date column, and the same row in CSV
        a5pq = tmp / "a5-parquet"
        a5pq.mkdir()
        # the files that are to run are working data when the exploratory study starts, so that the description binds them as working Items
        plain_ = pq("plain.parquet", "SELECT DATE '2024-01-01' + i::INTEGER AS day, i AS n, i * 0.5 AS v, 'R1' AS reach, [i, i + 1] AS pair "
                    "FROM range(300) t(i)", a5pq)
        tz_ = pq("tz.parquet", "SELECT TIMESTAMPTZ '2025-01-01 00:30:00+01' AS ts, 1.0 AS v", a5pq)
        frac_ = pq("frac.parquet", "SELECT DATE '2024-03-01' + i::INTEGER AS d, 20150.25 + i AS reading FROM range(5) t(i)", a5pq)
        # A7-07: the attack's files, working data from the start. Rows of 2025 spliced in where no column points, an INTERVAL of days
        # since 1970, and types the sandbox cannot bound.
        base_ = pq("a7-base.parquet", "SELECT DATE '2024-01-01' + i::INTEGER AS date, i * 0.5 AS v FROM range(300) t(i)", a5pq)
        raw_ = base_.read_bytes()
        foot_ = len(raw_) - 8 - int.from_bytes(raw_[-8:-4], "little")
        hid_ = a5pq / "a7-hidden.parquet"
        hid_.write_bytes(raw_[:foot_] + b"".join(f"2025-03-{d_:02d},1.5{d_}\n".encode() for d_ in range(1, 29)) + raw_[foot_:])
        base_.unlink()
        a7_sql = {"an INTERVAL of days since 1970": "SELECT DATE '2024-01-01' + i::INTEGER AS date, "
                  "to_days((DATE '2025-03-01' - DATE '1970-01-01') + i % 28) AS since_epoch FROM range(60) t(i)",
                  "an INTERVAL not named like a time": "SELECT DATE '2024-01-01' AS date, to_days(20150) AS span",
                  "bytes that are no geometry": "SELECT DATE '2024-01-01' AS date, '2025-03-01'::BLOB AS b",
                  "an INTERVAL inside a struct": "SELECT DATE '2024-01-01' AS date, {'s': to_days(20150)} AS st"}
        a7_files = {label: pq(f"a7-{n_}.parquet", sql, a5pq) for n_, (label, sql) in enumerate(a7_sql.items())}
        xp5 = fresh("E-A5-PQ", subject="reach_id=R51,gauge=G51", held_out_window="2025-01-01:2025-12-31", working_data=[str(a5pq)])
        known(xp5)
        size_ = script(xp5, "size.py", "import sys\nprint('bytes', len(open(sys.argv[1], 'rb').read()))\n")
        hidden = {"a list of dates": "SELECT DATE '2024-06-01' + i::INTEGER AS day, [DATE '2025-03-01' + i::INTEGER] AS obs_list FROM range(5) t(i)",
                  "a struct": "SELECT DATE '2024-06-01' AS day, {'t': DATE '2025-05-01', 'v': 4242.4242} AS reading FROM range(2)",
                  "a text column": "SELECT DATE '2024-06-01' AS day, '2025-07-04' AS label, 9.5 AS v FROM range(3)",
                  "a map's keys": "SELECT DATE '2024-06-01' AS day, MAP {'2025-08-01': 7.7} AS m",
                  "an integer column of days since 1970": "SELECT DATE '2024-06-01' AS day, 20200 + i::INTEGER AS k, 1.0 AS v FROM range(3) t(i)",
                  "an integer column of seconds since 1970": "SELECT DATE '2024-06-01' AS day, 1745000000::BIGINT AS k, 1.0 AS v",
                  "an integer column as YYYYMMDD": "SELECT DATE '2024-06-01' AS day, 20250704 AS k",
                  "a nested integer": "SELECT DATE '2024-06-01' AS day, [{'k': 20200}] AS deep"}
        caught = {}
        for n_, (label, sql) in enumerate(hidden.items()):
            caught[label] = "held-out window" in analysis(xp5, ["{python}", size_, str(pq(f"h{n_}.parquet", sql, a5pq))])
        con_ = st_.duck([a5pq])
        con_.execute(f"COPY (SELECT DATE '2024-06-01' AS day, 1.0 AS v) TO {st_.sql_text(str(a5pq / 'kv.parquet'))} "
                     "(FORMAT parquet, KV_METADATA {note: 'SITEB 2025-09-09 value 4242.4242'})")
        con_.close()
        caught["the footer's key-value metadata"] = "held-out window" in analysis(xp5, ["{python}", size_, str(a5pq / "kv.parquet")])
        (a5pq / "same.csv").write_text("day,label,v\n2024-06-01,2025-07-04,9.5\n")
        ok("A5-02: Parquet is read at least as strictly as text: a window date in " + ", ".join(caught) + " refuses the file, as the same "
           "date in CSV does" + (f" (let through: {[k for k, v in caught.items() if not v]})" if not all(caught.values()) else ""),
           all(caught.values()) and "held-out window" in analysis(xp5, ["{python}", size_, str(a5pq / "same.csv")]) and not breached(xp5.events()))
        ok("A5-02: a Parquet file of 2024 with counts, measured values, text and a nested list still runs; a time with an offset is "
           "read in UTC (00:30 on 2025-01-01 at +01 is 2024-12-31)",
           analysis(xp5, ["{python}", size_, str(plain_)]) == "" and analysis(xp5, ["{python}", size_, str(tz_)]) == "")
        ok("A5-02: under a release, a date past the cut-off in a nested column, a text column or an integer column is a date past it",
           all(release_problems_in_file(a5pq / f"h{n_}.parquet", "2024-12-31")[0] for n_ in (0, 2, 4)))
        # A6-01: the report's file. A DATE column named `d" + "z` beside `d` and a `z` of zeros: the sandbox's queries once read `"d" + "z"`,
        # the harmless `d`, and gave the analysis 50 rows of 2025 with an output record that said 2024-03-01 to 2024-04-19.
        inj_ = pq("inj.parquet", """SELECT DATE '2024-03-01' + i::INTEGER AS d, DATE '2025-03-01' + i::INTEGER AS "d"" + ""z", 0 AS z,
                  i * 0.5 AS v FROM range(50) t(i)""", a5pq)
        said_inj = analysis(xp5, ["{python}", size_, str(inj_)])
        ok("A6-01: a Parquet column whose name spells another column's expression is read as itself: its 50 rows dated in 2025 refuse the "
           "file before the analysis runs, and the exploratory study is not spoiled",
           "50 row(s) dated inside the held-out window" in said_inj and not breached(xp5.events())
           and parquet_in_words(inj_)["last"] == "2025-04-19")
        # A6-08: whole-number dates typed DECIMAL(8,0), or a whole-valued DOUBLE of days, refused by the first line
        caught8 = {}
        for label, sql in (("DECIMAL(8,0) as YYYYMMDD", "SELECT DATE '2024-03-01' + i::INTEGER AS d, (20250301 + i)::DECIMAL(8,0) AS code FROM range(20) t(i)"),
                           ("a whole DOUBLE of days", "SELECT DATE '2024-03-01' + i::INTEGER AS d, (20150 + i)::DOUBLE AS reading FROM range(20) t(i)"),
                           ("DECIMAL(12,2) of days", "SELECT DATE '2024-03-01' + i::INTEGER AS d, (20150 + i)::DECIMAL(12,2) AS r FROM range(5) t(i)"),
                           ("a list of whole DOUBLEs", "SELECT DATE '2024-03-01' AS d, [20160.0] AS r")):
            caught8[label] = "held-out window" in analysis(xp5, ["{python}", size_, str(pq(f"w{len(caught8)}.parquet", sql, a5pq))])
        ok("A6-08: whole-valued DECIMAL and DOUBLE values are read as whole numbers, so " + ", ".join(caught8) + " refuse the file at the "
           "first line; a value with a fractional part is a measured value and runs" + (f" (let through: {[k for k, v in caught8.items() if not v]})"
                                                                                       if not all(caught8.values()) else ""),
           all(caught8.values()) and analysis(xp5, ["{python}", size_, str(frac_)]) == "" and not breached(xp5.events()))
        # A6-20: the row-group statistics refuse on their own when the full read finds no row they show
        fake_ = a5pq / "fake-stats.parquet"
        shutil.copy(plain_, fake_)
        key_ = (str(fake_.resolve()), sf.sha_file(fake_))
        PARQUET_READ[key_] = {**parquet_reading(plain_), "row_groups": [{"column": "day", "row_group": 0, "min": "2024-01-01", "max": "2025-02-01"}]}
        said20 = parquet_problems(fake_, xp5.held_out(), "fake-stats.parquet")
        PARQUET_READ.pop(key_, None)
        ok("A6-20: a row group whose statistics hold a value inside the window that the full read did not find refuses the file, as a "
           "disagreement; statistics that only span the window do not", any("statistics" in q and "disagree" in q for q in said20)
           and not parquet_problems(plain_, xp5.held_out(), "plain.parquet"))

        # A7-07: an analysis is given a copy the tool writes from the columns' values, never the file's own bytes
        peek_ = script(xp5, "peek.py", "import duckdb, os, sys\nraw = open(sys.argv[1], 'rb').read()\n"
                       "print('spliced lines seen', raw.count(b',1.5'))\n"
                       "print('rows', duckdb.connect().execute(f\"select count(*) from read_parquet('{os.path.abspath(sys.argv[1])}')\").fetchone()[0])\n")
        said_hid = analysis(xp5, ["{python}", peek_, str(hid_)])
        r7 = last(xp5.events(), "analysis.run")
        rq7 = json.loads((xp5.d / "output-records" / f"{r7['data']['id']}.json").read_text()) if said_hid == "" else {}
        out7 = (xp5.d / rq7["output"]["file"]).read_text() if rq7 else ""
        given7 = (((rq7.get("ran_in") or {}).get("parquet_read_by_the_sandbox") or {}).get(str(hid_)) or {}).get("given_to_the_analysis") or {}
        ok("A7-07: an analysis given a Parquet file with rows spliced in where no column points sees every row and none of the spliced bytes: it "
           "is given a copy the tool wrote, which the output record names by checksum beside the file the sandbox read",
           said_hid == "" and "spliced lines seen 0" in out7 and "rows 300" in out7 and given7.get("from_sha256") == sf.sha_file(hid_)
           and given7.get("sha256") not in (None, sf.sha_file(hid_)) and not breached(xp5.events()))
        caught7 = {label: analysis(xp5, ["{python}", size_, str(f_)]) for label, f_ in a7_files.items()}
        ok("A7-07: " + ", ".join(caught7) + " refuse the file before the analysis runs (a span since 1970 read as a date, a type the sandbox cannot "
           "bound refused), and the exploratory study is not spoiled",
           "held-out window" in caught7["an INTERVAL of days since 1970"] and "held-out window" in caught7["an INTERVAL not named like a time"]
           and "cannot read bytes" in caught7["bytes that are no geometry"] and "nested type" in caught7["an INTERVAL inside a struct"]
           and not breached(xp5.events()))

        # A5-03: DuckDB's compiled module imported before the package
        duck_first = script(a5, "duck_first.py", "import importlib, sys\nfirst = sys.argv[1]\n"
                            "d = importlib.import_module(first)\ncon = d.connect()\n"
                            "print(first, con.execute(\"select current_setting('enable_external_access'), current_setting('lock_configuration'), "
                            "current_setting('autoinstall_known_extensions')\").fetchall())\n"
                            "for name, q in (('read', \"select * from read_csv('/etc/hostname')\"), ('unlock', 'SET enable_external_access = true'),\n"
                            "                ('directories', 'SET allowed_directories = []')):\n"
                            "    try:\n        con.execute(q)\n        print(name, 'RAN')\n    except Exception:\n        print(name, 'refused')\n"
                            "import duckdb\nprint('then duckdb', duckdb.sql('select 41 + 1').fetchall())\n")
        outs_ = {}
        for first_ in ("_duckdb", "duckdb"):
            analysis(a5, ["{python}", duck_first, first_])
            outs_[first_] = last(a5.events(), "analysis.run")["data"]["out_head"]
        ok("A5-03: DuckDB in an analysis is locked down whichever is imported first, the package or its compiled module `_duckdb`: no external "
           "access, the settings fixed, nothing read outside, and the package still works afterwards",
           all(f"{k} [(False, True, False)]" in v and "read refused" in v and "unlock refused" in v and "directories refused" in v
               and "RAN" not in v and "then duckdb [(42,)]" in v for k, v in outs_.items()))

        # A6-07: the guard taken off sys.meta_path before DuckDB is imported. The hook's settings cannot hold against that in-process; the kernel
        # sandbox keeps files from DuckDB whatever its settings, and the output record says which is which
        free_ = script(a5, "duckfree.py", "import sys\nsys.meta_path[:] = [f for f in sys.meta_path if type(f).__name__ != '_Finder']\n"
                       "import duckdb\ncon = duckdb.connect()\nprint('settings', con.execute(\"select current_setting('lock_configuration'), "
                       "current_setting('enable_external_access')\").fetchall())\n"
                       "p = '/'.join(" + repr(list((held2 / "record-2025.json").parts)) + ")[1:]\n"
                       "try:\n    print('read', len(con.execute('select * from read_json(?)', [p]).fetchall()))\nexcept Exception as err:\n"
                       "    print('read refused', type(err).__name__)\n")
        analysis(a5, ["{python}", free_])
        e7 = last(a5.events(), "analysis.run")["data"]
        ok("A6-07: an analysis that takes the guard off sys.meta_path gets DuckDB not locked down, as the attack showed; the output record says the settings can be "
           "taken off in the script's own process" + ("; and the kernel sandbox still keeps a held-out file outside the scratch folder from it"
                                                      if e7["ran_in"]["confined"] == CONFINED_BY_THE_KERNEL else " (no kernel sandbox on this machine)"),
           "settings [(False, True)]" in e7["out_head"] and "can take off" in str((e7["ran_in"].get("sandbox") or {}).get("duckdb") or "")
           and (e7["ran_in"]["confined"] != CONFINED_BY_THE_KERNEL or "read refused" in e7["out_head"]))

        # A5-06: what Landlock does not mediate, said in every output record
        probe_ = script(a5, "probe.py", "import os\nparts = " + repr(list((held2 / "record-2025.json").parts)) + "\np = os.path.join(*parts)\n"
                        "try:\n    open(p).read()\n    print('opened')\nexcept OSError as err:\n    print('open', type(err).__name__)\n"
                        "print('size', os.stat(p).st_size, 'exists', os.path.exists(p))\n")
        analysis(a5, ["{python}", probe_])
        e = last(a5.events(), "analysis.run")["data"]
        if kernel:
            ok("A5-06: with the kernel sandbox an analysis cannot open a file outside, and can still learn its size and that it exists; the "
               "output record says so plainly", "open PermissionError" in e["out_head"] and f"size {(held2 / 'record-2025.json').stat().st_size}" in e["out_head"]
               and "Landlock does not mediate stat" in e["ran_in"]["sandbox"]["not_kept_from"])
        else:
            ok("A5-06: the output record says what the sandbox does not keep from a script", "does not mediate stat" in e["ran_in"]["sandbox"]["not_kept_from"])

        # A5-07: a notebook's exported page is a second run, and shows what the analysis never printed
        two = script(a5, "two_runs_nb.py", nb_head + "@app.cell\ndef _():\n    import marimo as mo\n    shown = 8.539721 if mo.running_in_notebook() else 1.5\n"
                     "    print('printed', 1.5)\n    return (mo, shown)\n\n\n@app.cell\ndef _(mo, shown):\n    mo.md(f'displayed only on the page: {shown:.6f}')\n"
                     "    return\n" + nb_tail)
        said_two = said(cmd_run, a5, A(argv=["--", "uv", "run", two], why="a notebook that prints one number and shows another", export="html"))
        e = last(a5.events(), "analysis.run")["data"]
        pg = next((f_ for f_ in e["figures"] if f_["file"].endswith(PAGE)), None)
        ok("A5-07: a notebook's exported page is marked as a second run, not quotable, in its output record; a number shown only on the page is "
           "refused in a preliminary result that cites the analysis, and the analysis's printed number is taken" + (f" (the analysis said: {said_two[:300]})" if said_two else ""),
           said_two == "" and pg is not None and "8.539721" in (a5.d / pg["file"]).read_text() and "8.539721" not in e["out_head"]
           and pg.get("quotable") is False and "second run" in str(pg.get("page")) and e["ran_in"]["notebook"]["page"].get("quotable") is False
           and unbacked_numbers(a5, {"what_seems_true": "the gain is 8.539721", "evidence": [e["id"]]}, a5.events()) == ["8.539721"]
           and unbacked_numbers(a5, {"what_seems_true": "the gain is 1.5", "evidence": [e["id"]]}, a5.events()) == []
           and "second run" in "\n".join(figures_for_the_question({"figures": [], "evidence": [e["id"]]}, a5)))

        # A5-11: a recheck of an analysis logged the old way (no `ran_in`) ran with the kernel sandbox off; now it is refused and runs nothing
        old_ = script(a5, "old.py", "import os\nparts = " + repr(list((held2 / "record-2025.json").parts)) + "\n"
                      "try:\n    open(os.path.join(*parts)).read()\n    print('READ')\nexcept OSError as err:\n    print('kept out', type(err).__name__)\n"
                      f"try:\n    open({str(a5.d.parent / 'a5-recheck-marker.txt')!r}, 'w').write('x')\n    print('wrote outside')\n"
                      "except OSError as err:\n    print('no write', type(err).__name__)\n")
        analysis(a5, ["{python}", old_])
        e = json.loads(json.dumps(last(a5.events(), "analysis.run")["data"]))
        out_old = (a5.d / f"output-records/{e['id']}.out.txt").read_text().split("\n", 1)[1]
        rid = f"A-{count(a5.events(), 'analysis.run') + 1:03d}"
        e.pop("ran_in", None)
        output_record_old = json.loads((a5.d / f"output-records/{e['id']}.json").read_text())
        output_record_old.pop("ran_in", None)
        (a5.d / f"output-records/{rid}.json").write_text(json.dumps({**output_record_old, "id": rid}))
        (a5.d / f"output-records/{rid}.out.txt").write_text(f"[{WAY}: output of {rid}]\n" + out_old)
        a5.add("agent:tester-analysis", "analysis.run", {**e, "id": rid, "output_sha": sf.sha_text(f"[{WAY}: output of {rid}]\n" + out_old)})
        rechecked = io.StringIO()
        with contextlib.redirect_stdout(rechecked):
            said_old = _refusal(cmd_recheck, a5, A(analysis=rid))
        ok("A5-11: a recheck of an analysis logged before analyses ran in a scratch folder is refused and runs nothing, so it can neither read "
           "outside nor write beside the exploratory study" + (f" (it printed: {rechecked.getvalue()[:300]})" if rechecked.getvalue() else ""),
           "logged before analyses ran in a scratch folder" in said_old and "nothing is run" in said_old and rechecked.getvalue() == ""
           and not (a5.d.parent / "a5-recheck-marker.txt").exists())
        real_run, real_scratch, started_ = sandbox.run_sandboxed, run_in_scratch, []
        sandbox.run_sandboxed = lambda *a_, **k_: started_.append("run_sandboxed") or real_run(*a_, **k_)
        globals()["run_in_scratch"] = lambda *a_, **k_: started_.append("run_in_scratch") or real_scratch(*a_, **k_)
        try:
            ok("A5-11: with or without a kernel sandbox the tool can put up, the recheck of such an analysis starts nothing at all: no sandboxed "
               "run and no scratch folder", "nothing is run" in _refusal(cmd_recheck, a5, A(analysis=rid)) and started_ == [])
        finally:
            sandbox.run_sandboxed = real_run
            globals()["run_in_scratch"] = real_scratch

        # S1: no option is taken by its first letters
        def parses(words: list) -> bool:
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    build_parser().parse_args(words)
            except SystemExit:
                return False
            return True

        ok("an option is taken only when it is spelled out: `--b` is not `--by`",
           parses(["note", "--exploration", "x", "--by", "agent:a", "--kind", "missing", "--about", "a", "--text", "b"])
           and not parses(["note", "--exploration", "x", "--b", "agent:review-9", "--kind", "missing", "--about", "a", "--text", "b"])
           and not parses(["note", "--exploration", "x", "--b=human:someone", "--kind", "missing", "--about", "a", "--text", "b"])
           and not parses(["status", "--explor", "x"]))
        for check in ROUND_C:  # factory version 0.46.0: how the work is done, each in a folder of its own
            (tmp / check.__name__).mkdir()
            check(tmp / check.__name__, ok)
        for check in ROUND_D:  # factory version 0.47.0: plain acts, and the local-mode faults
            (tmp / check.__name__).mkdir()
            check(tmp / check.__name__, ok)
        for check in ROUND_048:  # factory version 0.48.0: two vocabularies, and plain output
            (tmp / check.__name__).mkdir()
            check(tmp / check.__name__, ok)
        for check in globals().get("ROUND_049", ()) + globals().get("ROUND_0491", ()) + globals().get("ROUND_055", ()):  # 0.49.0 the final outputs, 0.49.1 its fix round; a check that cannot run fails, and says why
            (tmp / check.__name__).mkdir()
            try:
                check(tmp / check.__name__, ok)
            except Exception as e:  # noqa: BLE001
                ok(f"0.49 {check.__name__} ran to its end ({type(e).__name__}: {' '.join(str(e).split())[:200]})", False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sf.Study.default_model = None
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1


# ---- factory version 0.46.0: how the work is done -------------------------------------------------------------------------------
# Each check below was seen to fail before its change. The fixture is an exploratory study of its own: one analysis that prints an
# estimate with its interval and a few counts, two choices, a reviewer named, and a preliminary result ready to record.
RC_PERSON = "Throwaway Placeholder"  # the person's name as an agent is told it, in a scratch folder: no one


def _rc_fixture(tmp: Path, name: str, quiet, own: str | None = None):
    """(the exploratory study, its preliminary result as a mapping, the preliminary result file) in a workspace of its own under `tmp`."""
    work = tmp / f"work-{name}"
    (work / "explorations").mkdir(parents=True, exist_ok=True)
    req = tmp / f"request-{name}.md"
    req.write_text("# Request\n\nHow fast is A rising, and how sure can we be?\n")
    wiki = tmp / f"wiki-{name}"
    (wiki / "gotchas").mkdir(parents=True, exist_ok=True)
    (wiki / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# toy wiki\n')
    page = wiki / "gotchas" / "rising.md"
    page.write_text("---\ntype: dataset-gotcha\nspheres: [hydrosphere]\ntitle: \"A rises in steps\"\ndescription: \"how fast A rises\"\n"
                    "tags: [a, rising]\ngenerated: { by: claude-code/test, at: 2026-01-01T00:00:00Z }\n"
                    "verified: { by: human:toy-responsible-scientist, at: 2026-01-02T00:00:00Z }\nstatus: stable\n---\n\n# A\n\nScore changes, not levels.\n")
    data = tmp / f"a-{name}.json"
    data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"},
                                "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "a": m * 1.0} for m in range(1, 13)]}))
    x = Exploration(work / "explorations" / name)
    quiet(_start_typed, x, A(request=str(req), id=name, working_data=[str(data)], subject=f"reach_id=R-{name},gauge=G-{name}", from_own_claim=own))
    quiet(cmd_reviewer, x, A(by="agent:tester-coordinating", reviewer="agent:tester-review"))
    quiet(cmd_known, x, A(bundle=[str(wiki)], question=None))
    quiet(cmd_read, x, A(concept=str(page), takes="score changes, not levels"))
    fit = tmp / f"fit-{name}.yaml"
    fit.write_text(yaml.safe_dump(RC_FIT))
    quiet(cmd_fit, x, A(by="agent:tester-coordinating", file=str(fit)))
    (x.d / "analyses" / "rate.py").write_text("print('rate 0.25 low -0.14 high 0.64 level 0.95 rows 12 of 42 lag 0.46')\n")
    quiet(cmd_run, x, A(argv=["--", "{python}", "analyses/rate.py"], why="how fast A rises", by="agent:tester-analysis"))
    quiet(cmd_choice, x, A(choice="errors as lag-one", alternative=["independent errors", "block bootstrap"], rests_on="monthly data", analysis="A-001"))
    quiet(cmd_choice, x, A(choice="all twelve months", alternative=["drop the first"], rests_on="A-001", analysis="A-001"))
    preliminary_result = {"estimate": {"value": 0.25, "low": -0.14, "high": 0.64, "level": 0.95, "units": "a month", "analysis": "A-001"},
            "summary": {"seems_true": "A seems to rise at 0.25 a month in 6 rows here.", "how_strong": "One analysis on one year of working data.",
                        "cannot_settle": "Whether the rate holds in another year."},
            "what_seems_true": "A rises at 0.25 a month, with an interval from -0.14 to 0.64, in 6 rows.",
            "how_it_was_found": "By fitting one line to the twelve months of A.", "evidence": ["A-001"],
            "choices_that_would_change_it": [{"choice": "CHOICE-001", "how": "independent errors narrow the interval"}],
            "choices_that_would_not": [{"choice": "CHOICE-002", "why": "the first month is ordinary"}], "pitfalls": [],
            "proposed_plan": {"question": "Is A rising faster than 0.1 a month?", "quantity_estimated": "the rate of A",
                              "difference_that_matters": "0.1 a month", "rule_sketch": "interval above 0.1"}}
    lf = x.d / "preliminary-result.yaml"
    lf.write_text(yaml.safe_dump(preliminary_result))
    return x, preliminary_result, lf


def _rc_review(tmp: Path, points: str, name: str = "review.md") -> str:
    f = tmp / name
    f.write_text("# Review (exploring)\n\nWhat I checked, and what I found.\n\n```points\n" + points + "\n```\n")
    return str(f)


def _selftest_reviews_by_consequence(tmp: Path, ok) -> None:
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-RC1", quiet)
    _rc_ready(x, quiet)
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    RA = lambda **kw: A(**{"by": "agent:tester-review", "read_preliminary_result": sf.sha_file(x.d / "preliminary-result.json"), **kw})  # noqa: E731
    bare = tmp / "bare-review.md"
    bare.write_text("# Review\n\nHoles: the interval rests on one year.\n")
    ok("0.46 reviews: a review that lists no points block is refused, and says the shape",
       "no points block" in said(cmd_review, x, RA(verdict="holes-found", file=str(bare))) and not count(x.events(), "review.verdict"))
    minor_only = _rc_review(tmp, '- minor: "in 6 rows" reads as a share; say how many of the 42')
    ok("0.46 reviews: holes-found is refused when every point is minor, a number or a word put in order",
       "only when at least one point is major" in said(cmd_review, x, RA(verdict="holes-found", file=minor_only)))
    changes = _rc_review(tmp, "- major: independent errors were never tried, and they would narrow the interval\n"
                              '- minor: "in 6 rows" reads as a share; say how many of the 42', "changes.md")
    ok("0.46 reviews: no-holes-found is refused when a point changes the conclusion",
       "change the conclusion, so the verdict is holes-found" in said(cmd_review, x, RA(verdict="no-holes-found", file=changes)))
    quiet(cmd_review, x, RA(verdict="holes-found", file=changes))
    st = stage_of(x)
    ok("0.46 reviews: the review records each point and its weight",
       [p["weight"] for p in last(x.events(), "review.verdict")["data"]["points"]] == ["major", "minor"])
    ok("0.46 reviews: after holes-found that change the conclusion, the next step is revise-or-end, not the decision",
       st["stage"] == "revise-or-end" and st["who"] == "analyst" and "independent errors" in " ".join(st["points_that_change_the_conclusion"]))
    sha = sf.sha_file(x.d / "preliminary-result.json")
    ok("0.46 reviews: while such points are open the decision is neither asked nor taken",
       "change the conclusion" in said(cmd_decision, x, A(by="human:throwaway-placeholder", answer="worth-testing", read_preliminary_result=sha, local_practice=True))
       and "change the conclusion" in said(cmd_told_the_agent, x, A(by="agent:tester-coordinating", answer="worth-testing", told_by=RC_PERSON,
                                                                   in_words="yes, worth testing", read_preliminary_result=sha)))
    ok("0.46 reviews: ending the rounds is the scientist's word, recorded by an agent with their name in words",
       "agent:" in said(cmd_told_the_agent, x, A(by="human:throwaway-placeholder", about="end-reviews", told_by=RC_PERSON,
                                                 in_words="enough rounds, I will weigh it", read_preliminary_result=sha))
       and "no actor's id" in said(cmd_told_the_agent, x, A(by="agent:tester-coordinating", about="end-reviews", told_by="human:x",
                                                            in_words="enough rounds, I will weigh it", read_preliminary_result=sha)))
    quiet(cmd_told_the_agent, x, A(by="agent:tester-coordinating", about="end-reviews", told_by=RC_PERSON,
                                   in_words="enough rounds, I will weigh the open point myself", read_preliminary_result=sha))
    st = stage_of(x)
    ok("0.46 reviews: once the scientist ends the rounds the preliminary result goes to the decision, with the open points shown plainly",
       st["stage"] == "decision" and "enough rounds" in st["review_rounds_ended"]
       and any("changes the conclusion" in p for p in st["open_points_of_the_last_review"]))
    qf = tmp / "q.yaml"
    qf.write_text(yaml.safe_dump({"what_the_preliminary_result_shows": "A seems to rise over the year of working data.",
                                  "why_it_might_matter": "A rising would change how the gauge is read.",
                                  "what_would_make_it_unremarkable": "If the rise were the usual seasonal swing of A."}))
    quiet(cmd_ask_decision, x, A(by="agent:tester-coordinating", file=str(qf), read_preliminary_result=sha))
    question = (x.d / "decision" / "QUESTION-001.md").read_text()
    ok("0.46 reviews: the decision question shows what the last review left open, in plain words",
       "What the last review left open" in question and "independent errors were never tried" in question and "You ended the review rounds" in question)
    ok("0.46 reviews: a correction that adds a count's wording is refused without a minor point, as before",
       "never numbers" in said(cmd_correct, x, A(by="agent:tester-analysis", old="in 6 rows", new="in 6 of the 42 rows", why="say of how many")))
    ok("0.46 reviews: a minor point is taken only from the review that stands, and only a minor point",
       "changes the conclusion" in said(cmd_correct, x, A(by="agent:tester-analysis", old="in 6 rows", new="in 6 of the 42 rows", why="x", minor="REVIEW-001:1"))
       and "not the review" in said(cmd_correct, x, A(by="agent:tester-analysis", old="in 6 rows", new="in 6 of the 42 rows", why="x", minor="REVIEW-009:2")))
    ok("0.46 reviews: a minor point that changes a count's wording is taken without a new version, and the review still stands",
       said(cmd_correct, x, A(by="agent:tester-analysis", old="in 6 rows here", new="in 6 of the 42 rows here", why="the review's minor point", minor="REVIEW-001:2")) == ""
       and review_stands(x.events()) and stage_of(x)["stage"] == "decision" and json.loads((x.d / "preliminary-result.json").read_text())["version"] == 1
       and "taking minor point 2 of REVIEW-001" in (x.d / "preliminary-result.md").read_text())
    ok("0.46 reviews: a minor point still refuses a changed number the review does not name as a copying error",
       "never numbers" in said(cmd_correct, x, A(by="agent:tester-analysis", old="0.25 a month, with", new="0.26 a month, with", why="x", minor="REVIEW-001:2")))
    ok("0.46 reviews: a log with a minor point correction checks out", check_log(x) == [])
    # a copying error a review names, put right by a minor point: the new number must be one the analysis printed
    y, _preliminary_result, yf = _rc_fixture(tmp, "E-RC2", quiet)
    _rc_ready(y, quiet)
    quiet(cmd_preliminary_result, y, A(by="agent:tester-analysis", file=str(yf)))
    copying = _rc_review(tmp, "- minor: the interval's top is copied as 0.64 where the analysis printed 0.46 for the lag\n"
                              "  copying-error: {preliminary-result-says: '0.64', printed: '0.46'}", "copying.md")
    ok("0.46 reviews: a minor-only review is recorded as no-holes-found with its minor points listed",
       said(cmd_review, y, A(by="agent:tester-review", verdict="no-holes-found", file=copying, read_preliminary_result=sf.sha_file(y.d / "preliminary-result.json"))) == ""
       and any("minor" in p for p in stage_of(y)["open_points_of_the_last_review"]))
    ok("0.46 reviews: a minor point that puts right the copying error the review named is taken",
       said(cmd_correct, y, A(by="agent:tester-analysis", old="from -0.14 to 0.64,", new="from -0.14 to 0.46,", why="copying error", minor="REVIEW-001:1")) == ""
       and "0.46," in json.loads((y.d / "preliminary-result.json").read_text())["what_seems_true"] and review_stands(y.events()))
    bad = _rc_review(tmp, "- minor: the top is copied wrongly as 0.46 and should read 0.47\n  copying-error: {preliminary-result-says: '0.46', printed: '0.47'}", "bad.md")
    z, _preliminary_result, zf = _rc_fixture(tmp, "E-RC3", quiet)
    _rc_ready(z, quiet)
    quiet(cmd_preliminary_result, z, A(by="agent:tester-analysis", file=str(zf)))
    quiet(cmd_review, z, A(by="agent:tester-review", verdict="no-holes-found", file=bad, read_preliminary_result=sf.sha_file(z.d / "preliminary-result.json")))
    ok("0.46 reviews: a copying error put right to a number no analysis printed is refused",
       "none of the analyses it cites printed" in said(cmd_correct, z, A(by="agent:tester-analysis", old="to 0.64,", new="to 0.47,", why="x", minor="REVIEW-001:1"))
       or "never numbers" in said(cmd_correct, z, A(by="agent:tester-analysis", old="to 0.64,", new="to 0.47,", why="x", minor="REVIEW-001:1")))


RC_FIT = {"answer_is": "checkable", "data_at_hand": "yes", "mostly": "judgement", "person_must_supply": "the rate that matters",
          "verdict": "fit-with-a-person-steering", "why": "the rate is a number, and its interval rests on a model of the errors",
          "taste_needed": "judgement about how the errors of A hang together from month to month",
          "model_may_already_know": "the record is public, so the model may already know roughly how it behaves from training"}
RC_CALL = {"choices": ["CHOICE-001"], "question": "Which model of the month-to-month errors of A should the interval rest on?",
           "why_it_decides": "the interval includes zero under one model and excludes it under another",
           "options": [{"option": "errors as lag-one", "effect_on_the_answer": "the interval runs from -0.14 to 0.64"},
                       {"option": "independent errors", "effect_on_the_answer": "the interval is narrower and may exclude zero"}]}


def _rc_ready(x, quiet) -> None:
    """What a preliminary result needs before it is recorded from factory version 0.46.0 on, beyond the fixture: the judgement call on the choice that
    would change it, put to the scientist and answered."""
    f = x.d.parent / f"call-{x.d.name}.yaml"
    f.write_text(yaml.safe_dump(RC_CALL))
    quiet(cmd_ask_the_scientist, x, A(by="agent:tester-coordinating", file=str(f)))
    quiet(cmd_told_the_agent, x, A(by="agent:tester-coordinating", about="judgement-call", call="CALL-001", told_by=RC_PERSON,
                                   in_words="use lag-one errors, months are not independent", chose="errors as lag-one"))


def _selftest_judgement_calls(tmp: Path, ok) -> None:
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-JC", quiet)
    ok("0.46 judgement calls: a preliminary result whose choice would change the answer is refused until that call is put to the scientist and answered",
       "is the scientist's call" in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))) and not count(x.events(), "preliminary-result.recorded"))
    cf = tmp / "call.yaml"
    cf.write_text(yaml.safe_dump(RC_CALL))
    ok("0.46 judgement calls: the agent that did the exploring does not put the call",
       "did part of this exploratory study" in said(cmd_ask_the_scientist, x, A(by="agent:tester-analysis", file=str(cf))))
    cf.write_text(yaml.safe_dump({**RC_CALL, "options": RC_CALL["options"][:1]}))
    ok("0.46 judgement calls: a call gives two or more options, each with its effect on the answer",
       "effect_on_the_answer" in said(cmd_ask_the_scientist, x, A(by="agent:tester-coordinating", file=str(cf))))
    cf.write_text(yaml.safe_dump({**RC_CALL, "choices": ["CHOICE-009"]}))
    ok("0.46 judgement calls: a call is about recorded choices", "not in the log" in said(cmd_ask_the_scientist, x, A(by="agent:tester-coordinating", file=str(cf))))
    cf.write_text(yaml.safe_dump(RC_CALL))
    quiet(cmd_ask_the_scientist, x, A(by="agent:tester-coordinating", file=str(cf)))
    page = (x.d / "judgement" / "CALL-001.md").read_text()
    ok("0.46 judgement calls: the first call is written in plain words with its options and their effect, and carries what the fit note said "
       "the work needs from a person", "how the errors of A hang together" in page and "the interval runs from -0.14 to 0.64" in page
       and "never chooses for you" in page)
    ok("0.46 judgement calls: asked and not answered, the preliminary result is still refused",
       "is the scientist's call" in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))))
    ok("0.46 judgement calls: the answer is the scientist's word, recorded by an agent", "agent:" in said(
        cmd_told_the_agent, x, A(by="human:throwaway-placeholder", about="judgement-call", call="CALL-001", told_by=RC_PERSON, in_words="use lag one errors")))
    quiet(cmd_told_the_agent, x, A(by="agent:tester-coordinating", about="judgement-call", call="CALL-001", told_by=RC_PERSON,
                                   in_words="use lag-one errors, months are not independent", chose="errors as lag-one"))
    ok("0.46 judgement calls: a call is answered once", "answered already" in said(
        cmd_told_the_agent, x, A(by="agent:tester-coordinating", about="judgement-call", call="CALL-001", told_by=RC_PERSON, in_words="no, use independent errors")))
    ok("0.46 judgement calls: status lists the call and that it is answered",
       stage_of(x)["judgement_calls"] == [{"call": "CALL-001", "choices": ["CHOICE-001"], "answered": True, "question": RC_CALL["question"]}])
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    md = (x.d / "preliminary-result.md").read_text()
    ok("0.46 judgement calls: the preliminary result is recorded once answered, before its first review, and shows the call under What you told the agent",
       "## What you told the agent" in md and "Which model of the month-to-month errors" in md and "months are not independent" in md
       and not count(x.events(), "review.verdict"))
    quiet(cmd_review, x, A(by="agent:tester-review", verdict="no-holes-found", file=_rc_review(tmp, "none", "nohole.md"), read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json")))
    quiet(cmd_decision, x, A(by="human:throwaway-placeholder", answer="worth-testing", read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json"), local_practice=True))
    quiet(cmd_end, x, A(by="agent:tester-analysis", outcome="preliminary-result", summary="A rises; worth a test"))
    quiet(cmd_hand_over, x, A(by="agent:tester-coordinating", study_id="STUDY-JC", local_practice=True))
    handed = (x.d / "hand-over" / "request.md").read_text()
    stub = yaml.safe_load((x.d / "hand-over" / "analysis-plan.stub.yaml").read_text())
    ok("0.46 judgement calls: the hand-over's request and the plan stub show what the scientist told the agent",
       "## What you told the agent" in handed and "months are not independent" in handed
       and "months are not independent" in str(stub.get("what_you_told_the_agent")))
    ok("0.46 judgement calls: the log checks out", check_log(x) == [])


RC_PUBLISHED = [{"cite": "A. Author and B. Author (2011)", "link": "https://doi.org/10.0000/example.2011",
                 "says": "removing the known swings of A leaves a steadier rise"}]


def _selftest_published(tmp: Path, ok) -> None:
    import io
    out = io.StringIO()

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-PUB", quiet)
    _rc_ready(x, quiet)
    for bad, words in (([{"cite": "Someone (2020)", "link": "see the library", "says": "it rises steadily"}], "a link to the work itself"),
                       ([{"cite": "Someone (2020)", "says": "it rises steadily"}], "list of citations"),
                       ({"none_found": ""}, "says in words what was searched")):
        lf.write_text(yaml.safe_dump({**preliminary_result, "published": bad}))
        ok(f"0.46 published: a malformed `published` is refused ({words})", words in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))))
    lf.write_text(yaml.safe_dump(preliminary_result))
    with contextlib.redirect_stdout(out):
        cmd_preliminary_result(x, A(by="agent:tester-analysis", file=str(lf)))
    ok("0.46 published: a preliminary result with no `published` is recorded, with a warning that names what to do, and status repeats it",
       "preliminary result check (a warning, not a refusal): the preliminary result has no `published` section" in out.getvalue()
       and "never make a citation up" in " ".join(stage_of(x)["preliminary_result_check_warnings"]) and "## What is published" in (x.d / "preliminary-result.md").read_text())
    lf.write_text(yaml.safe_dump({**preliminary_result, "published": RC_PUBLISHED}))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_preliminary_result(x, A(by="agent:tester-analysis", file=str(lf)))
    md = (x.d / "preliminary-result.md").read_text()
    ok("0.46 published: a preliminary result's citations are shown with their links under What is published, and no warning is given",
       "A. Author and B. Author (2011), <https://doi.org/10.0000/example.2011>: removing the known swings" in md
       and "preliminary result check" not in out.getvalue() and "preliminary_result_check_warnings" not in stage_of(x))
    lf.write_text(yaml.safe_dump({**preliminary_result, "published": {"no_search": "this session has no web search, so nothing published was read"}}))
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    ok("0.46 published: with no search to hand the preliminary result says so, plainly",
       "No search of published work was to hand: this session has no web search" in (x.d / "preliminary-result.md").read_text())
    lf.write_text(yaml.safe_dump({**preliminary_result, "published": RC_PUBLISHED}))
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    quiet(cmd_review, x, A(by="agent:tester-review", verdict="no-holes-found", file=_rc_review(tmp, "none", "nohole.md"), read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json")))
    quiet(cmd_decision, x, A(by="human:throwaway-placeholder", answer="worth-testing", read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json"), local_practice=True))
    quiet(cmd_end, x, A(by="agent:tester-analysis", outcome="preliminary-result", summary="A rises; worth a test"))
    quiet(cmd_hand_over, x, A(by="agent:tester-coordinating", study_id="STUDY-PUB", local_practice=True))
    stub = yaml.safe_load((x.d / "hand-over" / "analysis-plan.stub.yaml").read_text())
    ok("0.46 published: the hand-over's request and the plan stub carry the citations",
       "doi.org/10.0000/example.2011" in (x.d / "hand-over" / "request.md").read_text() and stub.get("published") == RC_PUBLISHED)


def _selftest_estimate_first(tmp: Path, ok) -> None:
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-EST", quiet)
    _rc_ready(x, quiet)
    lf.write_text(yaml.safe_dump({k: v for k, v in preliminary_result.items() if k != "estimate"}))
    ok("0.46 estimate first: a preliminary result without its estimate is refused, and says the shape",
       "`estimate` is missing" in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))))
    for change, words in (({"value": 0.26}, "A-001 did not print"), ({"analysis": "A-009"}, "an analysis the preliminary result cites"),
                          ({"low": 0.3}, "inside its interval"), ({"level": 95}, "between 0 and 1")):
        lf.write_text(yaml.safe_dump({**preliminary_result, "estimate": {**preliminary_result["estimate"], **change}}))
        ok(f"0.46 estimate first: a preliminary result's estimate is refused when {words}", words in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))))
    lf.write_text(yaml.safe_dump({**preliminary_result, "estimate": {"none": "short"}}))
    ok("0.46 estimate first: a preliminary result with no estimate says why in words", "five or more" in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))))
    lf.write_text(yaml.safe_dump(preliminary_result))
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    md = (x.d / "preliminary-result.md").read_text()
    short = md[md.index("## In short"):]
    ok("0.46 estimate first: the preliminary result's headline leads with the estimate and its interval in its units, before what seems true",
       short.split("\n")[2] == "**The estimate.** 0.25 a month (95 percent interval -0.14 to 0.64), from A-001."
       and short.index("**The estimate.**") < short.index("**What seems true.**"))
    ok("0.46 estimate first: status gives the estimate", stage_of(x)["estimate"].startswith("The estimate. 0.25 a month (95 percent interval"))
    quiet(cmd_review, x, A(by="agent:tester-review", verdict="no-holes-found", file=_rc_review(tmp, "none", "nohole.md"), read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json")))
    quiet(cmd_decision, x, A(by="human:throwaway-placeholder", answer="worth-testing", read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json"), local_practice=True))
    quiet(cmd_end, x, A(by="agent:tester-analysis", outcome="preliminary-result", summary="A rises; worth a test"))
    quiet(cmd_hand_over, x, A(by="agent:tester-coordinating", study_id="STUDY-EST", local_practice=True))
    handed = (x.d / "hand-over" / "request.md").read_text()
    ok("0.46 estimate first: the hand-over gives the estimate before the preliminary result's words",
       handed.index("**The estimate.** 0.25 a month") < handed.index("**The preliminary result.**"))


def _selftest_suggest(tmp: Path, ok) -> None:
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-SUG", quiet)
    _rc_ready(x, quiet)
    lf.write_text(yaml.safe_dump({**preliminary_result, "what_seems_true": "A clearly rises at 0.25 a month, with an interval from -0.14 to 0.64, which "
                                                             "confirms the idea; it is worth testing in a confirmatory study."}))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_preliminary_result(x, A(by="agent:tester-analysis", file=str(lf)))
    said = stage_of(x)["overclaiming"]
    ok("0.46 suggest: a preliminary result's loose words are suggestions with plainer words, and the preliminary result is recorded",
       count(x.events(), "preliminary-result.recorded") == 1 and any("`clearly`" in w and "plainer:" in w for w in said)
       and any("`confirms`" in w and "plainer: is consistent with, or shows" in w for w in said) and "plainer:" in out.getvalue())
    ok("0.46 suggest: the factory's own words in a preliminary result (worth testing, a confirmatory study) are never taken",
       [w.split("`")[1].lower() for w in said if "line" in w and "`" in w and "onfirm" in w.split("`")[1].lower()] == ["confirms"])


ROUND_C = (_selftest_reviews_by_consequence, _selftest_judgement_calls, _selftest_published, _selftest_estimate_first, _selftest_suggest)


def _selftest_not_a_date(tmp: Path, ok) -> None:
    """Factory version 0.47.0: an analysis's own files may hold a number or a date that is not data (a seed, a release's date in a comment), said
    so on its line with the marker `sandbox: not a date`; the date check skips that line, the analysis records it, and nothing else changes."""
    import io

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)
    work = tmp / "work"
    (work / "explorations").mkdir(parents=True)
    data = tmp / "rows.json"
    data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"},
                                "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "y": m * 1.0} for m in range(1, 13)]}))
    req = tmp / "request.md"
    req.write_text("# Request\n\nHow does y change over the year?\n")
    x = Exploration(work / "explorations" / "E-ND")
    with contextlib.redirect_stdout(io.StringIO()):
        _start_typed(x, A(by="agent:tester-analysis", request=str(req), id="E-ND", subject="record=toy,case=nd",
                          held_out_window="2025-01-01:2025-12-31", working_data=[str(data)], question="How does y change?"))
        cmd_reviewer(x, A(by="agent:tester-coordinating", reviewer="agent:tester-review"))
        cmd_known(x, A(by="agent:tester-analysis", bundle=[]))
    (x.d / "analyses").mkdir(exist_ok=True)
    plain = ('"""Monthly rows of the release of 2025-02-01."""\nimport json, random, sys\nrandom.seed(20250315)\n'
             "print('rows', len(json.load(open(sys.argv[1]))['rows']))\n")
    (x.d / "analyses" / "seeded.py").write_text(plain)
    LA = lambda s: A(by="agent:tester-analysis", argv=["--", "{python}", s, str(data)], why="how many rows there are")  # noqa: E731
    first = said(cmd_run, x, LA("analyses/seeded.py"))
    ok("0.47 not a date: a seed and a release's date in a docstring, unmarked, are refused, and the refusal says how to mark a line that is not data",
       "date inside the held-out window" in first and "sandbox: not a date" in first)
    marked = ('"""Monthly rows of the release of 2025-02-01."""  # sandbox: not a date\nimport json, random, sys\n'
              "random.seed(20250315)  # sandbox: not a date\nprint('rows', len(json.load(open(sys.argv[1]))['rows']))\n")
    (x.d / "analyses" / "marked.py").write_text(marked)
    ran = said(cmd_run, x, LA("analyses/marked.py"))
    e = last(x.events(), "analysis.run")
    ok("0.47 not a date: with each line marked the analysis runs, and its event records the marked lines, file and line number",
       ran == "" and e is not None and e["data"].get("not_a_date") == [{"file": "analyses/marked.py", "line": 1}, {"file": "analyses/marked.py", "line": 3}])
    (x.d / "analyses" / "both.py").write_text("START = '2025-05-01'  # sandbox: not a date\nprint('rows', 12)\nEND = '2025-06-01'\n")
    ok("0.47 not a date: the marker covers its own line only; an unmarked date on another line is still refused",
       "date inside the held-out window" in said(cmd_run, x, LA("analyses/both.py")))
    (x.d / "analyses" / "needs_numpy.py").write_text("import numpy\nprint('rows', 12)\n")
    needs = said(cmd_run, x, LA("analyses/needs_numpy.py"))
    ok("0.47 packages: a `{python}` analysis whose script imports a package that Python lacks is refused before it runs, saying to use `uv run`",
       "numpy" in needs and "uv run" in needs and "# /// script" in needs)
    ok("0.47 not a date: a date the analysis prints is data, marker or not, and is checked as before",
       "sandbox: not a date" in (HERE / "parts" / "explore" / "dates.py").read_text() and not text_problems("2025-05-01  # sandbox: not a date", x.held_out(), "what the analysis printed") == [])


ROUND_D = (_selftest_not_a_date,)


def _selftest_data_outside(tmp: Path, ok) -> None:
    """Factory version 0.47.0: working data stays outside the repository; an exploratory study that names a data file inside the repository that
    holds it is refused at its start, saying where data belongs, not found by the validator at the close."""
    import io
    work = tmp / "repo"
    (work / "explorations").mkdir(parents=True)
    (work / "data").mkdir()
    common.git("init", "-q", str(work), policy="no-git-variables")
    rows = "date,value\n" + "".join(f"2024-{m:02d}-15,{m}\n" for m in range(1, 13))
    (work / "data" / "monthly.csv").write_text(rows)
    outside = tmp / "outside-data"
    outside.mkdir()
    (outside / "monthly.csv").write_text(rows)
    req = tmp / "request.md"
    req.write_text("# Request\n\nHow does the value change over the year?\n")

    def start(name: str, data: Path) -> str:
        x = Exploration(work / "explorations" / name)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(_start_typed, x, A(by="agent:tester-analysis", request=str(req), id=name, subject=f"record=toy,case={name}",
                                               held_out_window="2025-01-01:2025-12-31", working_data=[str(data)], question="How does it change?"))
    inside = start("E-IN", work / "data")
    ok("0.47 data outside: an exploratory study whose working data is a data file inside the repository is refused at its start, saying where "
       "data belongs", "inside the repository" in inside and "outside the repository" in inside and not (work / "explorations" / "E-IN" / "exploration-log.jsonl").exists())
    ok("0.47 data outside: the same data in a folder outside the repository starts", start("E-OUT", outside) == "")


ROUND_D += (_selftest_data_outside,)


def _selftest_two_vocabularies(tmp: Path, ok) -> None:
    """Factory version 0.48.0: what the exploring tool writes for a person uses the scientist's words (a preliminary result, held-out data,
    held out), and its start prints no Python list."""
    import io
    work = tmp / "work"
    (work / "explorations").mkdir(parents=True)
    data = tmp / "rows.json"
    data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"},
                                "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "y": m * 1.0} for m in range(1, 13)]}))
    req = tmp / "request.md"
    req.write_text("# Request\n\nHow does y change over the year?\n")
    x = Exploration(work / "explorations" / "E-W48")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        _start_typed(x, A(by="agent:tester-analysis", request=str(req), id="E-W48", subject="record=toy,case=w48",
                          how="sites never unblinded", held_out_sites="G7,G9", working_data=[str(data)], question="How does y change?"))
    said = out.getvalue()
    ok("0.48 plain: the start says what is held out in words, with no Python list" + ("" if "G7, G9" in said else f" (said: {said[:200]})"),
       "Held out" in said and "G7, G9" in said and "[" not in said and "'" not in said)
    ok("0.48 words: a preliminary result's banner and status use the scientist's words, and a preliminary result written before is still known for one",
       "preliminary result, not a finding" in BANNER and "held-out data" in BANNER and "preliminary result" in PRELIMINARY_RESULT_STATUS_WORDS
       and OLD_BANNER.startswith("**Exploring.** This is a preliminary result") and PRELIMINARY_RESULT_STATUS.startswith("a preliminary result, not a finding"))
    ok("0.48 words: an answer to \"is it worth testing?\" reads as words",
       common.decision_label("worth-testing") == "worth testing" and common.decision_label("not-worth-testing") == "not worth testing")


ROUND_048 = (_selftest_two_vocabularies,)


def _selftest_review_3(tmp: Path, ok) -> None:
    """Factory version 0.48.1, from the third documents review: `explore.py status` at a terminal reads as sentences in the scientist's
    words (its JSON is unchanged for a script or an agent); the preliminary result and the hand-over request do not run a sentence of the agent's
    into the tool's, and say "the preliminary result was corrected" with its verb."""
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    y, _preliminary_result, yf = _rc_fixture(tmp, "E-R3", quiet)
    _rc_ready(y, quiet)
    quiet(cmd_preliminary_result, y, A(by="agent:tester-analysis", file=str(yf)))
    preliminary_result_md = (y.d / "preliminary-result.md").read_text()
    ok("0.48.1 words: the preliminary result ends the agent's description of what was explored before the tool's sentence on working data",
       "Working data outside the exploratory study" in preliminary_result_md and not re.search(r"[^.!?] Working data outside the exploratory study", preliminary_result_md))
    copying = _rc_review(tmp, "- minor: the interval's top is copied as 0.64 where the analysis printed 0.46 for the lag\n"
                              "  copying-error: {preliminary-result-says: '0.64', printed: '0.46'}", "copying.md")
    sha = sf.sha_file(y.d / "preliminary-result.json")
    quiet(cmd_review, y, A(by="agent:tester-review", verdict="no-holes-found", file=copying, read_preliminary_result=sha))
    quiet(cmd_correct, y, A(by="agent:tester-analysis", old="from -0.14 to 0.64,", new="from -0.14 to 0.46,", why="copying error", minor="REVIEW-001:1"))
    sha = sf.sha_file(y.d / "preliminary-result.json")
    quiet(cmd_told_the_agent, y, A(by="agent:tester-coordinating", answer="worth-testing", told_by=RC_PERSON,
                                   in_words="yes, worth a proper test", read_preliminary_result=sha))
    st = stage_of(y)
    plain = globals().get("status_in_plain_words")  # absent before 0.48.1, where this check is to fail and not to crash
    words = "\n".join(plain(st, False)) if plain else json.dumps(st)
    piped = io.StringIO()
    with contextlib.redirect_stdout(piped):
        cmd_status(y, A(json=False))
    ok("0.48.1 plain: `explore.py status` for a person reads as sentences in the scientist's words, with no JSON; to a script it is the JSON"
       + ("" if "Is it worth testing? Worth testing" in words else f" (said: {words[:200]})"),
       words.startswith("E-R3: ") and "{" not in words and "Is it worth testing? Worth testing" in words and "preliminary result" in words
       and not [old for line in words.splitlines() for old, _, _ in sf.neighbour("check_words").found_in(line, sf.neighbour("check_words").load(sf.REPO))]
       and json.loads(piped.getvalue())["stage"] == st["stage"])
    quiet(cmd_end, y, A(by="agent:tester-analysis", outcome="preliminary-result", summary="A seems to rise", file=None))
    quiet(cmd_hand_over, y, A(by="agent:tester-coordinating", study_id="STUDY-R3", local_practice=False))
    handed = (y.d / "hand-over" / "request.md").read_text()
    ok("0.48.1 words: the hand-over says the preliminary result was corrected since its review, with the verb"
       + ("" if "The preliminary result was corrected 1 time(s) since" in handed else f" (said: {[ln for ln in handed.splitlines() if 'since' in ln][:1]})"),
       "The preliminary result was corrected 1 time(s) since, each taking a minor point that review named" in handed)


ROUND_048 += (_selftest_review_3,)


def _selftest_final_outputs(tmp: Path, ok) -> None:
    """Factory version 0.49.0: the one screen at the top of preliminary-result.md, and `trail`, the table of what was tried, from the log only."""
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-FO", quiet)
    _rc_ready(x, quiet)
    (x.d / "analyses" / "broken.py").write_text("import sys\nsys.exit(3)\n")
    quiet(cmd_run, x, A(argv=["--", "{python}", "analyses/broken.py"], why="a second way that went nowhere", by="agent:tester-analysis"))
    long = {**preliminary_result, "choices_that_would_change_it": [{"choice": "CHOICE-001", "how": "independent errors would narrow the interval " * 30}]}
    lf.write_text(yaml.safe_dump(long))
    ok("0.49 one screen: a preliminary result whose top would not fit the one screen the settings allow is refused",
       "one screen at the top of preliminary-result.md" in said(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf))) and not count(x.events(), "preliminary-result.recorded"))
    lf.write_text(yaml.safe_dump(preliminary_result))
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    md = (x.d / "preliminary-result.md").read_text()
    top = md[md.index("## In short"):md.index("The rest of this page is the preliminary result in full")]
    ok("0.49 one screen: the top of preliminary-result.md is the same one screen as a study's result page: the estimate first, how it stands, what seems "
       "true, and the caveats that would change the conclusion",
       top.split("\n")[2].startswith("**The estimate.** 0.25 a month (95 percent interval -0.14 to 0.64)") and "**How it stands.** A preliminary result" in top
       and "**What could change the conclusion.**" in top and "- Whether the rate holds in another year." in top
       and "- Independent errors narrow the interval." in top and sf.page_words(top) <= 250 and md.index("## In short") < md.index("**The question.**"))
    t = trail_of(x.events())
    ok("0.49 trail: what was tried comes from the log only: each analysis, figure and choice, and the failed analysis as a dead end",
       [r["id"] for r in t["analyses"]] == ["A-001", "A-002"] and [c["id"] for c in t["choices"]] == ["CHOICE-001", "CHOICE-002"]
       and [d["ref"] for d in t["dead_ends"]] == ["A-002"] and [r["kind"] for r in t["rows"] if r["kind"] not in ("call", "told")] == ["analysis", "choice", "choice", "analysis", "dead end"])  # 0.49.1 adds the calls
    words = trail_in_words("E-FO", t)
    ok("0.49 trail: at a terminal it is a sentence of counts and a compact table of short sentences, no JSON",
       words[0].startswith("What was tried in E-FO, from its log: 2 analyses, 0 figure(s), 2 choice(s)")  # 0.49.1 adds the calls, early answers and notes
       and words[0].endswith("and 1 dead end(s).")
       and "in plain words" in words[2] and "{" not in "\n".join(words) and len(words) >= 3 + len(t["rows"]))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_trail(x, A(json=True))
    ok("0.49 trail: with --json (or wherever the output is not a terminal) it is the same trail as JSON", json.loads(out.getvalue())["rows"] == t["rows"])


ROUND_049 = (_selftest_final_outputs,)


def _selftest_0491_trail_and_early(tmp: Path, ok) -> None:
    """Factory version 0.49.1: the scientist's early answers have a place (told the agent, with the question as put), shown in the preliminary result and
    the trail; the trail lists the judgement calls with their answers and the notes, and wraps its words, never cutting one."""
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    x, preliminary_result, lf = _rc_fixture(tmp, "E-EA", quiet)
    early = dict(by="agent:tester-coordinating", about="early-answer", told_by=RC_PERSON, in_words="A change of 0.05 a month would matter; less would not.")
    ok("0.49.1 early answers: one is refused without the question the agent asked, with its question mark",
       "--question" in said(cmd_told_the_agent, x, A(**early, question="the difference that matters")) and not count(x.events(), "early.answered"))
    ok("0.49.1 early answers: one is recorded by an agent only, never under a person's id",
       "recorded by that agent" in said(cmd_told_the_agent, x, A(**{**early, "by": "human:throwaway-placeholder"}, question="What difference would matter to you here?")))
    quiet(cmd_told_the_agent, x, A(**early, question="What difference in the rate would matter to you, and why?"))
    e = next((e for e in x.events() if e["kind"] == "early.answered"), None)
    ok("0.49.1 early answers: the scientist's early answer is recorded in their words with the question as put, standing told the agent",
       e is not None and e["data"]["in_words"] == early["in_words"] and e["data"]["route"] == "told-the-agent" and e["data"]["told_by"] == RC_PERSON
       and e["data"]["question"] == "What difference in the rate would matter to you, and why?")
    _rc_ready(x, quiet)
    quiet(cmd_note, x, A(by="agent:tester-analysis", kind="missing", about="the record", text="No page on this record in the wiki.", evidence=None))
    long_why = "whether the rate holds when the start moves, " + "with an extraordinarily-long-hyphenated-word-that-must-not-be-cut " * 3 + "and more"
    quiet(cmd_run, x, A(argv=["--", "{python}", "analyses/rate.py"], why=long_why, by="agent:tester-analysis"))
    quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
    md = (x.d / "preliminary-result.md").read_text()
    ok("0.49.1 early answers: the preliminary result shows the early answer under what you told the agent",
       "What difference in the rate would matter to you, and why? (EARLY-001, an early answer)" in md
       and early["in_words"] in md)
    ok("0.49.1 words: the preliminary result's one screen asks plainly for the answer to the question is it worth testing?, and each caveat starts "
       "with a capital", "then for your answer to the question: is it worth testing?" in md
       and all(ln[2:3].isupper() for ln in md[md.index("**What could change the conclusion.**"):].split("\n\n")[1].splitlines() if ln.startswith("- ")))
    t = trail_of(x.events())
    kinds = [r["kind"] for r in t["rows"]]
    ok("0.49.1 trail: it lists the early answer, the judgement call with the scientist's answer, and the note",
       "told" in kinds and "call" in kinds and "note" in kinds and kinds.index("told") < kinds.index("call")
       and any(early["in_words"] in r["what"] for r in t["rows"]) and any("use lag-one errors" in r["what"] for r in t["rows"]))
    words = trail_in_words("E-EA", t)
    body = words[3:]
    w = max(len(r["ref"]) for r in t["rows"])
    start = 2 + 3 + 2 + 8 + 2 + w + 2
    texts = []
    for ln in body:
        if ln[:start].strip():
            texts.append(ln[start:])
        else:
            texts[-1] += " " + ln[start:]
    ok("0.49.1 trail: at a terminal no text is cut: each row's words wrap at word breaks and read back whole",
       len(texts) == len(t["rows"]) and all(a.split() == r["what"].split() for a, r in zip(texts, t["rows"]))
       and any("extraordinarily-long-hyphenated-word-that-must-not-be-cut" in ln for ln in body))


ROUND_0491 = (_selftest_0491_trail_and_early,)


# ---- factory version 0.55.0: an exploratory study started from the scientist's own claim ------------------------------------------
def _selftest_055_own_claim(tmp: Path, ok) -> None:
    import io

    def quiet(fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*args)

    def said(fn, *args) -> str:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _refusal(fn, *args)

    kept = os.environ.get("SCIENCE_FACTORY_HOME")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            sf._selftests()["_seed_home"](tmp, studies=tmp / "work-E-OWN" / "studies")
        x, preliminary_result, lf = _rc_fixture(tmp, "E-OWN", quiet, own="placeholder2019:claim-1")
        start = x.started()
        ok("0.55 own claim: an exploratory study started from the scientist's own claim records it in its request and its start, and status says so",
           sf.OWN_CLAIM_HEAD in (x.d / "request.md").read_text() and start["data"]["own_claim"]["candidate"] == "claim-1"
           and start["data"]["request"]["sha"] == sf.sha_file(x.d / "request.md") and "own claim" in stage_of(x).get("own_claim", ""))
        copied = tmp / "copied-request.md"
        shutil.copyfile(x.d / "request.md", copied)
        other = Exploration(x.d.parent / "E-COPY")
        ok("0.55 review M2: a copied request that says it tests your own claim cannot start an exploratory study without the claim",
           "says it tests your own claim" in said(_start_typed, other, A(request=str(copied), id="E-COPY", subject="reach_id=R-C,gauge=G-C"))
           and not other.log.exists())
        _rc_ready(x, quiet)
        quiet(cmd_preliminary_result, x, A(by="agent:tester-analysis", file=str(lf)))
        RA = lambda **kw: A(**{"by": "agent:tester-review", "read_preliminary_result": sf.sha_file(x.d / "preliminary-result.json"), **kw})  # noqa: E731
        plain = _rc_review(tmp, '- minor: "in 6 rows" reads as a share; say how many of the 42', "plain.md")
        ok("0.55 own claim: a review of an exploratory study of the scientist's own claim that does not speak to confirmation bias is refused",
           "confirmation bias" in said(cmd_review, x, RA(verdict="no-holes-found", file=plain)) and not count(x.events(), "review.verdict"))
        (tmp / "bias.md").write_text("# Review (exploring)\n\nConfirmation bias: no recorded choice favours the 2019 claim, and the preliminary result reads the interval no more kindly than the record allows.\n\n```points\n"
                                     '- minor: "in 6 rows" reads as a share; say how many of the 42\n```\n')
        quiet(cmd_review, x, RA(verdict="no-holes-found", file=str(tmp / "bias.md")))
        ok("0.55 own claim: a review that speaks to confirmation bias is recorded", count(x.events(), "review.verdict") == 1)
        rd = tmp / "method-readme.md"
        rd.write_text("# break-line\n\n**What it computes.** The rate of A as one line through the months, printed once.\n\n"
                      "**On what inputs.** One JSON file of working data with a list under `rows`.\n\n"
                      "**Known limits.** It fits one straight line and reads nothing but the one file.\n")
        methods = tmp / "methods"
        ok("0.55 method: a method of your own work not confirmed gives no provenance", "is not a confirmed method" in said(
            cmd_promote, x, A(by="agent:tester-analysis", analysis="A-001", name="break-line", readme=str(rd), methods=str(methods), from_library="placeholder2019:claim-1")))
        quiet(cmd_promote, x, A(by="agent:tester-analysis", analysis="A-001", name="break-line", readme=str(rd), methods=str(methods), from_library="placeholder2019:method-1"))
        mj = json.loads((methods / "break-line" / "method.json").read_text())
        ok("0.55 method: a method promoted from your own work's code records where it came from, in method.json and its README, with the same simulation study",
           mj["from_library"]["library"] == "placeholder2019" and mj["from_library"]["own"] and mj["from_library"]["candidate"] == "method-1"
           and "in your library as placeholder2019" in (methods / "break-line" / "README.md").read_text() and (methods / "break-line" / "simulation_study.py").is_file())
    finally:
        if kept is None:
            os.environ.pop("SCIENCE_FACTORY_HOME", None)
        else:
            os.environ["SCIENCE_FACTORY_HOME"] = kept


ROUND_055 = (_selftest_055_own_claim,)


def _selftest_0601_held_out_copy(tmp: Path, ok) -> None:
    """Factory version 0.60.1, after the review of the leftovers round: a path held out with `--held-out-data-path` is recorded from the
    exploratory study's folder, so a copy of the repository guards its own held-out data, and never another repository's."""
    import io
    work = tmp / "a"
    (work / "explorations").mkdir(parents=True)
    outside = tmp / "outside-data"
    outside.mkdir()
    (outside / "monthly.csv").write_text("date,value\n" + "".join(f"2024-{m:02d}-15,{m}\n" for m in range(1, 13)))
    req = tmp / "request.md"
    req.write_text("# Request\n\nHow does the value change over the year?\n")
    x = Exploration(work / "explorations" / "E-HO")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        said = _refusal(_start_typed, x, A(by="agent:tester-analysis", request=str(req), id="E-HO", subject="record=toy,case=E-HO",
                                           held_out_window="2025-01-01:2025-12-31", working_data=[str(outside / "monthly.csv")],
                                           held_out_data_path=[str(work / "incoming" / "next.json")], question="How does it change?"))
    ok("0.60.1 held-out path: started, the path is recorded from the exploratory study's folder" + (f" (said: {said})" if said else ""),
       not said and x.held_out().get("paths_from_exploration") == ["../../incoming/next.json"] and not x.held_out().get("paths"))
    shutil.copytree(work, tmp / "b")
    shutil.move(str(work), str(tmp / "gone"))
    there = Exploration(tmp / "b" / "explorations" / "E-HO")
    (tmp / "b" / "incoming").mkdir()
    (tmp / "b" / "incoming" / "next.json").write_text("{}")
    ok("0.60.1 held-out path: in a copy, the held-out data arriving in the copy's own place is seen",
       any("held-out data is in the workspace" in q and str(tmp / "b" / "incoming" / "next.json") in q for q in check_log(there)))
    (tmp / "b" / "incoming" / "next.json").unlink()
    (tmp / "gone" / "incoming").mkdir()
    (tmp / "gone" / "incoming" / "next.json").write_text("{}")
    shutil.move(str(tmp / "gone"), str(work))
    ok("0.60.1 held-out path: and held-out data in the other repository is not this one's",
       not any("held-out data is in the workspace" in q for q in check_log(there)))


ROUND_055 += (_selftest_0601_held_out_copy,)
