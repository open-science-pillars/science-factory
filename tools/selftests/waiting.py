# The self-test of tools/waiting.py, moved out of it unchanged. Not a tool and not a module of its own: `waiting.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in waiting.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- self-test
def selftest() -> int:
    """Scratch workspaces in each state: each item appears once, with the right next step, and leaves when done."""
    results = []

    def check(name: str, ok) -> None:
        results.append((name, bool(ok)))

    A, XA, person = sf.A, explore.A, "human:throwaway-placeholder"
    sf.Study.default_model = "selftest-model"
    sf.Study.default_route = sf.PRACTICE
    sf.PLATFORM_CALL = sf._dead_platform
    sf.STAND_INS_COUNT = True
    quiet = contextlib.redirect_stdout(io.StringIO())
    with tempfile.TemporaryDirectory() as t, quiet:
        tmp = Path(t).resolve()
        ws = tmp / "ws"
        (ws / "studies").mkdir(parents=True)

        def now_() -> dict:
            return waiting([ws], sf.FACTORY)

        def items(what: str, path: str | None = None) -> list:
            return [i for g in now_()["groups"] for i in g["items"] if i["what"] == what and (path is None or g["path"] == path)]

        check("an empty workspace waits on nobody", now_()["counts"]["items"] == 0 and "Nothing waits" in in_words(now_()))
        # a study whose known-answer tests fail
        bad = sf._fresh(ws / "studies", "FAILING", start=A(id="FAILING", question=sf.PLAN["question"], by="agent:coordinating"))
        toy = (bad.d / "toy.py").read_text()
        (bad.d / "toy.py").write_text("import sys\nif sys.argv[1] == 'known-answers':\n    sys.exit(3)\n" + toy)
        with contextlib.suppress(Refused):
            sf.cmd_test(bad, A(what="known-answers", by="agent:analysis"))
        got = items("a-test-failed", "studies/FAILING")
        check("a failed known-answer test appears once, for the analysis agent, with the command to run it again",
              len(got) == 1 and got[0]["who"] == "agent:analysis" and "test known-answers --study studies/FAILING" in got[0]["next_step"]["command"])
        (bad.d / "toy.py").write_text(toy)
        sf.cmd_test(bad, A(what="known-answers", by="agent:analysis"))
        check("and leaves once the tests pass", not items("a-test-failed", "studies/FAILING"))
        # a lock request written and not merged
        s = sf._fresh(ws / "studies", "LOCKING", start=A(id="LOCKING", question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(s, A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(s, A(what="working-data", by="agent:analysis"))
        check("a study whose tests pass and whose request is not written waits on no person", not [g for g in now_()["groups"] if g["path"] == "studies/LOCKING"])
        sf.cmd_request_lock(s, A(by="agent:coordinating"))
        got = items("lock-request-not-merged", "studies/LOCKING")
        check("a lock request written and not merged appears once, for people, with the evidence to read, the pull requests to open and "
              "the request's thirty-second summary",
              len(got) == 1 and got[0]["who"] == "people" and "studies/LOCKING/lock-request/EVIDENCE.md" in got[0]["next_step"]["do"]
              and got[0]["details"]["summary"].startswith("## What you are deciding") and "## What being wrong would cost" in got[0]["details"]["summary"]
              and got[0]["next_step"]["open"].startswith("https://github.com/example-org/example-studies/pulls?q=")
              and got[0]["since"] == s.last("lock.requested")["at"])
        (s.d / "toy.py").write_text((s.d / "toy.py").read_text() + "\n# changed after the request\n")
        got = items("lock-request-not-merged", "studies/LOCKING")
        check("a request that no longer matches the files is not offered for approval: the coordinating agent writes it again",
              len(got) == 1 and got[0]["who"] == "agent:coordinating" and "request-lock --study studies/LOCKING" in got[0]["next_step"]["command"])
        (s.d / "toy.py").write_text((s.d / "toy.py").read_text().replace("\n# changed after the request\n", ""))
        sf.cmd_lock(s, A(by=person, evidence=sf.URL, local_practice=True))
        check("the item leaves when the lock is recorded", not items("lock-request-not-merged", "studies/LOCKING"))
        check("a practice lock is no act to verify, and the study waits on nobody", not [g for g in now_()["groups"] if g["path"] == "studies/LOCKING"])
        # a definition change blocking the opening
        planted = tmp / "factory-copy"
        shutil.copytree(sf.FACTORY, planted)
        w = waiting([ws], planted)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "opening-blocked" and g["path"] == "studies/LOCKING"]
        check("the same definition copied elsewhere is the same tree: nothing blocks", not got)
        (planted / "agents" / "review" / "agent.md").write_text((planted / "agents" / "review" / "agent.md").read_text() + "\nAn edit after the lock.\n")
        w = waiting([ws], planted)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "opening-blocked" and g["path"] == "studies/LOCKING"]
        check("a definition changed after the lock appears as blocking the opening, with what changed and a new lock request as the way on",
              len(got) == 1 and any("lock recorded" in r for r in got[0]["details"]["reasons"]) and "request-lock" in got[0]["next_step"]["command"])
        (ws / "factory-pin.yaml").write_text(yaml.safe_dump({"carried_on_old_version": [{"study": "studies/LOCKING", "commit_before_update": "a" * 40}]}))
        w = waiting([ws], planted)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "opening-blocked" and g["path"] == "studies/LOCKING"]
        check("a study the factory update carried on its old version is told to open from a checkout of the commit before the update",
              len(got) == 1 and got[0]["next_step"]["command"] == f"git worktree add ../LOCKING-as-locked {'a' * 40}")
        (ws / "factory-pin.yaml").unlink()
        # an opening whose fetch failed, voidable
        (s.d / "fetch-is-down").write_text("down\n")
        with contextlib.suppress(Refused):
            sf.cmd_open_held_out(s, A(test="held-out", by="agent:coordinating", local_practice=True))
        got = items("opening-fetch-failed", "studies/LOCKING")
        check("an opening whose fetch failed and left nothing appears once, for the coordinating agent, with the command that writes the void request",
              len(got) == 1 and got[0]["details"]["voidable"] and got[0]["who"] == "agent:coordinating"
              and "request-void --study studies/LOCKING --test held-out" in got[0]["next_step"]["command"])
        (s.d / "fetch-is-down").unlink()
        sf.cmd_request_void(s, A(test="held-out", by="agent:coordinating", reason="the provider was down, exit 7"))
        got = items("void-request-not-merged", "studies/LOCKING")
        check("once the agent writes the void request it waits on a person, with its thirty-second summary, in place of the failed opening",
              len(got) == 1 and got[0]["who"] == "people" and "Whether to let unblinding 1" in got[0]["details"]["summary"]
              and not items("opening-fetch-failed", "studies/LOCKING"))
        sf.cmd_void_unread(s, A(test="held-out", by=person, evidence=sf.URL, reason="the provider was down"))
        check("and leaves once a person voids it", not items("opening-fetch-failed", "studies/LOCKING") and not items("void-request-not-merged", "studies/LOCKING"))
        sf.cmd_open_held_out(s, A(test="held-out", by="agent:coordinating", local_practice=True))
        sf.cmd_attach(s, A(by="agent:analysis", file=str(_file(tmp, "finding.md", sf.PRACTICE_WORDS + "\n\n" + sf.HS + " a finding\n"))))
        sf._result_page(s, tmp)  # the result page, written at the finding step (definition 0.49.0)
        sf.cmd_review(s, A(by="agent:review", verdict="approve", file=str(_file(tmp, "v.md", "APPROVE"))))
        sf.cmd_request_signature(s, A(by="agent:coordinating", decision="signed", anchor=sf._posted(s), comment=None, evidence=None))
        got = items("signature-request-not-merged", "studies/LOCKING")
        check("a signature request written and not merged appears once, for the steward",
              len(got) == 1 and "the scientist who signs off" in got[0]["wanted"] and "signature-request/EVIDENCE.md" in got[0]["next_step"]["do"])
        sf.cmd_signature(s, A(by=person, evidence=sf.URL, decision="signed", anchor=sf._posted(s), comment=None, local_practice=True))
        check("and leaves once the signature is recorded", not items("signature-request-not-merged", "studies/LOCKING"))

        # a study waiting on a release
        fd = sf.fresh_tool()
        src = tmp / "source"
        src.mkdir()
        months = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-07"]
        csv = src / "monthly.csv"
        csv.write_text("Source,Year,Mean\n" + "".join(f"A,{mo},{(i % 7) / 10:.4f}\n" for i, mo in enumerate(months)))
        meta = fd.describe_here(csv=str(csv), date_column="Year", series_column="Source", period="year", subject="record=toy-monthly",
                                what="a made-up monthly series", release="next-update", cadence="monthly", stac=str(tmp / "described"), place="global")
        # the provider's catalog, asked once the dates say the release can be out: it lists the release's months
        published = sf.neighbour("stac").as_stac(tmp / "published", {"subject": {"record": "toy-monthly"}, "items": [
            {"id": "A-2026-08-to-10", "series": "A", "start": "2026-08-01", "end": "2026-10-31", "count": 3}]})
        prop = tmp / "proposals" / "next.yaml"
        fd.cmd_propose(fd.A(metadata=str(meta), what="the next monthly updates", why="they come after every month explored",
                            unfair="a reprocessing of the old months would make it unfair", studies=str(ws / "studies"), out=str(prop),
                            kind="next-release", release="next-update", periods=3, catalog=str(published)))
        r = sf.Study(ws / "studies" / "RELEASE")
        sf.cmd_start(r, A(id="RELEASE", question=sf.PLAN["question"], by="agent:coordinating", fresh_data=str(prop), working_data=[str(csv)]))
        plan = json.loads(json.dumps(sf.PLAN))
        plan["data"]["held_out"].update(window={"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": "RELEASE"},
                                        fresh_data=os.path.relpath(prop, r.d))
        (r.d / "toy.py").write_text(sf.TOY.replace("POWER", "0.9").replace("TESTED", "None"))
        r.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        sf.cmd_test(r, A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(r, A(what="working-data", by="agent:analysis"))
        sf.cmd_lock(r, A(by=person, evidence=sf.URL, local_practice=True))
        try:
            sf.TODAY = "2026-09-15"
            got = items("waiting-on-a-data-release", "studies/RELEASE")
            check("a locked study whose release cannot be out yet appears once, with the cut-off, the periods the plan needs from the "
                  "metadata's cadence and how many have not ended", len(got) == 1 and got[0]["details"]["cut_off"] == "2026-07-31"
                  and got[0]["details"]["periods_needed"] == 3 and got[0]["details"]["periods_not_ended"] == 2
                  and "the release after 2026-07-31: 2 of 3 monthly period(s)" in got[0]["wanted"] and "2026-11-01" in got[0]["next_step"]["do"])
            sf.TODAY = "2026-11-27"
            check("and leaves when the last period has ended", not items("waiting-on-a-data-release", "studies/RELEASE"))
        finally:
            sf.TODAY = None

        # a merge found, not verified; and verified
        if shutil.which("git"):
            repo = tmp / "repo"
            (repo / "studies").mkdir(parents=True)
            g = lambda *w_: sf.git("-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=s@example.invalid", "-c", "commit.gpgsign=false", *w_)  # noqa: E731
            sha = lambda ref="HEAD": g("rev-parse", ref).stdout.strip()  # noqa: E731
            g("init", "-q", "-b", "main")
            (repo / "README.md").write_text("throwaway\n")
            g("add", "-A"), g("commit", "-q", "-m", "start")
            g("checkout", "-q", "-b", "lock/M")
            m = sf._fresh(repo / "studies", "MERGED", start=A(id="MERGED", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(m, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(m, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(m, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "lock request")
            head = sha()
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/M")
            merge = sha()
            rec = tmp / "record.json"
            rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                       "merged": True, "merge_commit": merge, "base": "main", "merged_by": "octo-steward",
                                       "approved": [{"login": "octo-steward", "commit_id": head}]}))
            route = sf.Study.default_route
            sf.Study.default_route = None
            try:
                sf.cmd_lock(m, A(by="platform:github", record_merge=merge, platform_record=str(rec), evidence=None))
                g("add", "-A"), g("commit", "-q", "-m", "record the lock")
                got = [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "lock-merged-not-verified"]
                check("a lock merged and not verified appears once, standing as a merge found, not re-checked now, with the command "
                      "that asks GitHub", len(got) == 1 and got[0]["standing"].startswith(sf.MERGE_FOUND) and NOT_RECHECKED in got[0]["standing"]
                      and "verify-acts --study studies/MERGED" in got[0]["next_step"]["command"])
                check("its request is no longer listed as waiting to be merged",
                      not [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "lock-request-not-merged"])
                with contextlib.suppress(Refused):
                    sf.cmd_open_held_out(m, A(test="held-out", by="agent:coordinating"))
                got = [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "opening-refused"]
                check("an opening refused because GitHub could not be asked appears once, with the token as the way on, nothing used up",
                      len(got) == 1 and got[0]["details"]["result"] == sf.NOT_CHECKED and "GH_TOKEN=YOUR-READ-TOKEN" in got[0]["next_step"]["command"]
                      and "open-held-out --study studies/MERGED" in got[0]["next_step"]["command"] and not m.last("opening.started"))
                sf.PLATFORM_CALL = sf._stand_in_platform(m, "lock", merge, head)
                got = waiting([repo], sf.FACTORY)
                check("asked now and confirmed (a stand-in's answer, in this self-test only), the lock is verified and the item leaves",
                      not [i for gr in got["groups"] for i in gr["items"] if i["what"] == "lock-merged-not-verified"])
                sf.cmd_open_held_out(m, A(test="held-out", by="agent:coordinating"))
                check("and once the opening is made, the refused opening leaves too",
                      not [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "opening-refused"])
            finally:
                sf.PLATFORM_CALL = sf._dead_platform
                sf.Study.default_route = route
        else:
            check("git is needed for the merged-lock checks", False)

        # explorations: a reviewed lead with no so what, try-instead, and an expert
        xw = tmp / "xw"
        (xw / "studies").mkdir(parents=True)
        x = _exploration_to_review(tmp, xw)
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]]
        sw = [i for i in got if i["what"] == "so-what-wanted"]
        check("a reviewed lead with no so what appears once, for a person, who tells the agent; the step is the agent's command that records "
              "their words, standing told the agent, with the path from the workspace and the lead's checksum",
              len(sw) == 1 and sw[0]["who"] == "people" and "tells the coordinating agent" in sw[0]["next_step"]["do"]
              and "standing `told the agent`" in sw[0]["next_step"]["do"]
              and f"told-the-agent --exploration explorations/X1 " in sw[0]["next_step"]["command"] and "--told-by" in sw[0]["next_step"]["command"]
              and f"--read-lead {sf.sha_file(x.d / 'lead.json')}" in sw[0]["next_step"]["command"] and len(got) == 1)
        (xw / TRACKING).write_text("explorations/X1: 14\n")
        w = waiting([xw], sf.FACTORY)
        check("with tracking-issues.yaml, the group names its issue, the step opens it, and the issue is listed as waiting",
              w["groups"][0]["tracking_issue"]["number"] == 14 and w["groups"][0]["items"][0]["next_step"]["open"].endswith("/issues/14")
              and w["tracking_issues"] == [{"workspace": str(xw.resolve()), "path": "explorations/X1", "number": 14,
                                            "url": "https://github.com/example-org/example-studies/issues/14", "waiting": True,
                                            "kind": "exploration", "stage": "so-what"}])
        lead = sf.sha_file(x.d / "lead.json")
        explore.cmd_so_what(x, XA(by=person, answer="try-instead", direction="look at the low end of the record", read_lead=lead, local_practice=True))
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]]
        check("after try-instead, the so what is no longer wanted, and the direction waits for an agent to pick it up",
              [i["what"] for i in got] == ["try-instead-not-picked-up"] and got[0]["details"]["direction"] == "look at the low end of the record")
        explore.cmd_note(x, XA(by="agent:analysis-x", kind="missing", about="the low end", text="Looked at the low end, as asked.", evidence=None))
        check("and leaves once an agent has worked on it", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]])
        w = waiting([xw], sf.FACTORY)
        check("an issue whose work waits on nobody is listed as not waiting, for the label to come off", w["tracking_issues"][0]["waiting"] is False)
        y = _exploration_to_review(tmp, xw, "X2")
        explore.cmd_so_what(y, XA(by=person, answer="needs-an-expert", expertise="someone who knows the gauge at low stage",
                                  read_lead=sf.sha_file(y.d / "lead.json"), local_practice=True))
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X2"]
        check("a lead that needs an expert appears once, naming the expertise, its standing practice",
              [i["what"] for i in got] == ["expert-wanted"] and "the gauge at low stage" in got[0]["wanted"] and "practice" in got[0]["standing"])
        explore.cmd_so_what(y, XA(by=person, answer="not-interesting", reason="a shared source of error explains it",
                                  read_lead=sf.sha_file(y.d / "lead.json"), local_practice=True))
        check("and leaves once the expert answers", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X2"])

        # a draft in the queue
        pages = xw / QUEUE / "pages"
        pages.mkdir(parents=True)
        page = pages / "a-pitfall.md"
        page.write_text("---\n" + yaml.safe_dump({"type": "pitfall", "title": "A pitfall seen while exploring", "status": "draft",
                                                  "generated": {"by": "selftest-model", "at": "2026-11-20T00:00:00Z"},
                                                  "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"], "by": "agent:curating"}}) + "---\n\n# A pitfall\n")
        (pages.parent / "index.md").write_text("# Drafts waiting for the steward\n")
        got = [(gr["path"], i) for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "draft-awaiting-the-steward"]
        check("a drafted page appears once, under the exploration it was drafted from, for a steward, since the time it was drafted",
              len(got) == 1 and got[0][0] == "explorations/X1" and got[0][1]["since"] == "2026-11-20T00:00:00Z"
              and got[0][1]["details"]["page"] == "knowledge-queue/pages/a-pitfall.md")
        check("the steward tells the agent whether to accept it: the step is the agent's command that records their word (told-the-agent)",
              "knowledge.py told-the-agent --queue knowledge-queue --wiki WIKI --page pages/a-pitfall.md" in got[0][1]["next_step"]["command"]
              and "accepted, not signed" in got[0][1]["next_step"]["do"])
        w = waiting([xw], sf.FACTORY)
        check("the oldest group comes first", [gr["path"] for gr in w["groups"]][0] == "explorations/X1")
        page.unlink()
        check("and leaves when the steward has taken it out of the queue", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]
                                                                               if i["what"] == "draft-awaiting-the-steward"])
        both = waiting([ws, xw], sf.FACTORY)
        check("several workspaces are listed together, each group saying its own", {gr["workspace"] for gr in both["groups"]} <= {str(ws.resolve()), str(xw.resolve())}
              and both["workspaces"] == [str(ws.resolve()), str(xw.resolve())])
        text = in_words(waiting([xw], sf.FACTORY))
        check("the plain words say how the standings were asked, and nothing is written into the workspace",
              NOT_RECHECKED in text and not (xw / "waiting.json").exists())
        z = _exploration_to_review(tmp, xw, "X3")
        breach = {"look": "LOOK-009", "what": ["a set-aside date"]}
        z.add("agent:analysis-x", "fence.breached", breach)
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X3"]
        check("a spoiled exploration appears as blocked, for the analysis agent to end it as a stop", [i["what"] for i in got] == ["exploration-spoiled"]
              and "--outcome stop" in got[0]["next_step"]["command"])
        explore.cmd_end(z, XA(by="agent:analysis-x", outcome="stop", summary="spoiled: a set-aside date reached a look"))
        check("and leaves once it is ended as a stop", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X3"])
        cli = sf.subprocess.run([sys.executable, str(Path(__file__).resolve()), "--workspace", str(xw), "--json"], capture_output=True, text=True,
                                env={k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN")})
        check("the command prints the JSON its docstring documents", cli.returncode == 0 and json.loads(cli.stdout)["schema"] == SCHEMA
              and set(json.loads(cli.stdout)) == {"schema", "asked_at", "standings", "workspaces", "repository", "groups", "tracking_issues", "counts", "says"})
        _selftest_local_words(tmp, check)
        _selftest_two_vocabularies(tmp, check)
    failed = [n for n, ok in results if not ok]
    for n, ok in results:
        print(("PASS  " if ok else "FAIL  ") + n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1


def _file(tmp: Path, name: str, text: str) -> Path:
    p = tmp / name
    p.write_text(text)
    return p


def _exploration_to_review(tmp: Path, ws: Path, name: str = "X1"):
    """An exploration in a workspace, taken to a reviewed lead: started with a year set aside, one look, a lead, a review."""
    A = explore.A
    x = explore.Exploration(ws / "explorations" / name)
    data = ws / "data" / name / "record.json"
    data.parent.mkdir(parents=True, exist_ok=True)
    data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"},
                                "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "x": m * 1.0, "y": m * 2.0} for m in range(1, 13)]}))
    request = _file(tmp, f"request-{name}.md", "# Request\n\nDoes y follow x, and where does it not?\n")
    explore._start_typed(x, A(by="agent:analysis-x", request=str(request), id=name, subject=f"record=toy,case={name}",
                           set_aside_window="2025-01-01:2025-12-31", working_data=[str(data)], question="Does y follow x?"))
    explore.cmd_reviewer(x, A(by="agent:coordinating-x", reviewer="agent:review-x"))
    explore.cmd_known(x, A(by="agent:analysis-x", bundle=[]))
    (x.d / "looks").mkdir(exist_ok=True)
    (x.d / "looks" / "ratio.py").write_text("import json, sys\nrows = json.load(open(sys.argv[1]))['rows']\n"
                                            "print('rows', len(rows))\n")
    explore.cmd_look(x, A(by="agent:analysis-x", argv=["--", "{python}", "looks/ratio.py", str(data)], why="how many rows there are"))
    lead = {"estimate": {"none": "the looks count rows and give no estimate with an interval"}, "summary": {"looks_true": "In 2024 y seems to follow x over twelve months.", "how_strong": "One look at one year of working data.",
                        "cannot_settle": "Whether it holds in 2025, which was set aside."},
            "what_looks_true": "y looks as if it follows x over the 2024 rows.", "how_it_was_found": "One look at the rows.",
            "evidence": ["LOOK-001"], "choices_that_would_change_it": [], "choices_that_would_not": [], "pitfalls": ["one year only"],
            "proposed_plan": {"question": "Over 2025, does y follow x within five percent?", "quantity_estimated": "the ratio of y to x",
                              "difference_that_matters": "five percent, proposed", "rule_sketch": "supported if the interval lies inside the band"}}
    lf = _file(tmp, f"lead-{name}.yaml", yaml.safe_dump(lead, sort_keys=False))
    explore.cmd_lead(x, A(by="agent:analysis-x", file=str(lf)))
    rv = _file(tmp, f"review-{name}.md", "# Review (exploring)\n\nChecked the log and the look. One hole: one year only.\n\n"
               "```points\n- changes-the-conclusion: one year only, so the ratio may not hold in another\n```\n")
    explore.cmd_review(x, A(by="agent:review-x", verdict="holes-found", file=str(rv), read_lead=sf.sha_file(x.d / "lead.json")))
    explore.cmd_told_the_agent(x, A(by="agent:coordinating-x", about="end-reviews", told_by="Throwaway Placeholder",
                                    in_words="enough review rounds, I will weigh the hole", read_lead=sf.sha_file(x.d / "lead.json")))
    return x


def _selftest_local_words(tmp: Path, check) -> None:
    """Definition 0.47.0: in local mode the list speaks of this machine, never of pull requests or tokens, and names the person's one
    short command for each act."""
    A, person = sf.A, "human:throwaway-placeholder"
    lf = sf.local_factory(tmp / "lf")
    ws = tmp / "local-ws"
    (ws / "studies").mkdir(parents=True)
    saved = sf.Study.default_route
    sf.Study.default_route = None
    try:
        s = sf._fresh(ws / "studies", "LOCAL-W")
        sf.cmd_test(s, A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(s, A(what="working-data", by="agent:analysis"))
        sf.cmd_request_lock(s, A(by="agent:coordinating", factory=str(lf)))
        w = waiting([ws], lf)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "lock-request-not-merged"]
        text = in_words(w)
        check("0.47 local words: in local mode the lock that waits names `sf.py approve`, nothing to fill in",
              len(got) == 1 and got[0]["next_step"]["command"].endswith("sf.py approve") and "YOUR-ID" not in got[0]["next_step"]["command"])
        check("0.47 local words: in local mode the standings speak of this machine's ledger, with no token and no GitHub",
              "token" not in w["standings"]["words"] and "GH_TOKEN" not in text and "GitHub" not in text and "record of approvals" in w["standings"]["words"])
        sf.cmd_lock(s, A(by=person, local=True, factory=str(lf)))
        (s.d / "fetch-is-down").write_text("")
        sf.cmd_open_held_out(s, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        (s.d / "fetch-is-down").unlink()
        failed = [i for g in waiting([ws], lf)["groups"] for i in g["items"] if i["what"] == "opening-fetch-failed"]
        sf.cmd_request_void(s, A(test="held-out", by="agent:coordinating", reason="the provider was down", factory=str(lf)))
        void = [i for g in waiting([ws], lf)["groups"] for i in g["items"] if i["what"] == "void-request-not-merged"]
        check("0.47 local words: a failed fetch and its void, in local mode, speak of no pull request, and the void names `sf.py retry-opening`",
              len(failed) == 1 and "pull request" not in json.dumps(failed) and len(void) == 1 and "pull request" not in json.dumps(void)
              and void[0]["next_step"].get("command", "").endswith("sf.py retry-opening"))
    finally:
        sf.Study.default_route = saved


def _selftest_two_vocabularies(tmp: Path, check) -> None:
    """Definition 0.48.0: the list a person reads names the acts and the stages in the scientist's words, and shows no item id; the
    JSON keeps the factory's names, which scripts read."""
    A = sf.A
    lf = sf.local_factory(tmp / "lf48")
    ws = tmp / "ws48"
    (ws / "studies").mkdir(parents=True)
    saved = sf.Study.default_route
    sf.Study.default_route = None
    try:
        s = sf._fresh(ws / "studies", "WORDS-W")
        sf.cmd_test(s, A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(s, A(what="working-data", by="agent:analysis"))
        sf.cmd_request_lock(s, A(by="agent:coordinating", factory=str(lf)))
        w = waiting([ws], lf)
        text = in_words(w)
        check("0.48 words: the list names the act waiting as registering the plan, the stage in words, and shows no item id",
              "Registering the plan:" in text and "registering the plan (it waits on you)" in text and "lock-request-not-merged" not in text
              and "steward" not in text and "ledger" not in text)
        check("0.48 words: the JSON keeps the factory's names for the item and the stage",
              [i["what"] for g in w["groups"] for i in g["items"]] == ["lock-request-not-merged"] and w["groups"][0]["stage"] == "lock")
    finally:
        sf.Study.default_route = saved
