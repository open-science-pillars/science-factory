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
        # a study whose simulation study fail
        bad = sf._fresh(ws / "studies", "FAILING", start=A(id="FAILING", question=sf.PLAN["question"], by="agent:coordinating"))
        toy = (bad.d / "toy.py").read_text()
        (bad.d / "toy.py").write_text("import sys\nif sys.argv[1] == 'simulation-study':\n    sys.exit(3)\n" + toy)
        with contextlib.suppress(Refused):
            sf.cmd_test(bad, A(what="simulation-study", by="agent:analyst"))
        got = items("a-test-failed", "studies/FAILING")
        check("a failed simulation study appears once, for the analyst, with the command to run it again",
              len(got) == 1 and got[0]["who"] == "agent:analyst" and "test simulation-study --study studies/FAILING" in got[0]["next_step"]["command"])
        (bad.d / "toy.py").write_text(toy)
        sf.cmd_test(bad, A(what="simulation-study", by="agent:analyst"))
        check("and leaves once the tests pass", not items("a-test-failed", "studies/FAILING"))
        # a registration request written and not merged
        s = sf._fresh(ws / "studies", "REGISTERING", start=A(id="REGISTERING", question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(s, A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(s, A(what="working-data", by="agent:analyst"))
        check("a study whose tests pass and whose request is not written waits on no person", not [g for g in now_()["groups"] if g["path"] == "studies/REGISTERING"])
        sf.cmd_request_registration(s, A(by="agent:coordinating"))
        got = items("registration-request-not-merged", "studies/REGISTERING")
        check("a registration request written and not merged appears once, for people, with the evidence to read, the pull requests to open and "
              "the request's summary",
              len(got) == 1 and got[0]["who"] == "people" and "studies/REGISTERING/registration-request/EVIDENCE.md" in got[0]["next_step"]["do"]
              and got[0]["details"]["summary"].startswith("## What you are deciding") and "## What being wrong would cost" in got[0]["details"]["summary"]
              and got[0]["next_step"]["open"].startswith("https://github.com/example-org/example-studies/pulls?q=")
              and got[0]["since"] == s.last("registration.requested")["at"])
        (s.d / "toy.py").write_text((s.d / "toy.py").read_text() + "\n# changed after the request\n")
        got = items("registration-request-not-merged", "studies/REGISTERING")
        check("a request that no longer matches the files is not offered for approval: the coordinating agent writes it again",
              len(got) == 1 and got[0]["who"] == "agent:coordinating" and "request-registration --study studies/REGISTERING" in got[0]["next_step"]["command"])
        (s.d / "toy.py").write_text((s.d / "toy.py").read_text().replace("\n# changed after the request\n", ""))
        sf.cmd_registration(s, A(by=person, evidence=sf.URL, local_practice=True))
        check("the item leaves when the registration is recorded", not items("registration-request-not-merged", "studies/REGISTERING"))
        check("a practice registration is no act to verify, and the study waits on nobody", not [g for g in now_()["groups"] if g["path"] == "studies/REGISTERING"])
        # a factory change blocking the unblinding
        planted = tmp / "factory-copy"
        shutil.copytree(sf.FACTORY, planted)
        w = waiting([ws], planted)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "unblinding-blocked" and g["path"] == "studies/REGISTERING"]
        check("the same factory copied elsewhere is the same tree: nothing blocks", not got)
        (planted / "agents" / "review" / "agent.md").write_text((planted / "agents" / "review" / "agent.md").read_text() + "\nAn edit after the registration.\n")
        w = waiting([ws], planted)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "unblinding-blocked" and g["path"] == "studies/REGISTERING"]
        check("a factory changed after the registration appears as blocking the unblinding, with what changed and a new registration request as the way on",
              len(got) == 1 and any("registration recorded" in r for r in got[0]["details"]["reasons"]) and "request-registration" in got[0]["next_step"]["command"])
        (ws / "factory-pin.yaml").write_text(yaml.safe_dump({"carried_on_old_version": [{"study": "studies/REGISTERING", "commit_before_update": "a" * 40}]}))
        w = waiting([ws], planted)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "unblinding-blocked" and g["path"] == "studies/REGISTERING"]
        check("a study the factory update carried on its old version is told to open from a checkout of the commit before the update",
              len(got) == 1 and got[0]["next_step"]["command"] == f"git worktree add ../REGISTERING-as-registered {'a' * 40}")
        (ws / "factory-pin.yaml").unlink()
        # an unblinding whose fetch failed, retryable
        (s.d / "fetch-is-down").write_text("down\n")
        with contextlib.suppress(Refused):
            sf.cmd_unblind(s, A(test="held-out", by="agent:coordinating", local_practice=True))
        got = items("unblinding-fetch-failed", "studies/REGISTERING")
        check("an unblinding whose fetch failed and left nothing appears once, for the coordinating agent, with the command that writes the retry request",
              len(got) == 1 and got[0]["details"]["retryable"] and got[0]["who"] == "agent:coordinating"
              and "request-retry --study studies/REGISTERING --test held-out" in got[0]["next_step"]["command"])
        (s.d / "fetch-is-down").unlink()
        sf.cmd_request_retry(s, A(test="held-out", by="agent:coordinating", reason="the provider was down, exit 7"))
        got = items("retry-request-not-merged", "studies/REGISTERING")
        check("once the agent writes the retry request it waits on a person, with its summary, in place of the failed unblinding",
              len(got) == 1 and got[0]["who"] == "people" and "Whether to let unblinding 1" in got[0]["details"]["summary"]
              and not items("unblinding-fetch-failed", "studies/REGISTERING"))
        sf.cmd_retry(s, A(test="held-out", by=person, evidence=sf.URL, reason="the provider was down"))
        check("and leaves once a person retries it", not items("unblinding-fetch-failed", "studies/REGISTERING") and not items("retry-request-not-merged", "studies/REGISTERING"))
        sf.cmd_unblind(s, A(test="held-out", by="agent:coordinating", local_practice=True))
        sf.cmd_attach(s, A(by="agent:analyst", file=str(_file(tmp, "finding.md", sf.PRACTICE_WORDS + "\n\n" + sf.HS + " a finding\n"))))
        sf._result_page(s, tmp)  # the result page, written at the finding step (factory version 0.49.0)
        sf.cmd_review(s, A(by="agent:review", verdict="approve", file=str(_file(tmp, "v.md", "APPROVE"))))
        sf.cmd_request_sign_off(s, A(by="agent:coordinating", decision="signed", anchor=sf._posted(s), comment=None, evidence=None))
        got = items("sign-off-request-not-merged", "studies/REGISTERING")
        check("a sign-off request written and not merged appears once, for the responsible scientist",
              len(got) == 1 and "the scientist who signs off" in got[0]["wanted"] and "sign-off-request/EVIDENCE.md" in got[0]["next_step"]["do"])
        sf.cmd_sign_off(s, A(by=person, evidence=sf.URL, decision="signed", anchor=sf._posted(s), comment=None, local_practice=True))
        check("and leaves once the sign-off is recorded", not items("sign-off-request-not-merged", "studies/REGISTERING"))

        # a study waiting on a release
        fd = sf.held_out_tool()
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
        sf.cmd_start(r, A(id="RELEASE", question=sf.PLAN["question"], by="agent:coordinating", held_out_data=str(prop), working_data=[str(csv)]))
        plan = json.loads(json.dumps(sf.PLAN))
        plan["data"]["held_out"].update(window={"start": "2026-08-01", "end": "2026-10-31"}, pair={"record": "toy-monthly", "case": "RELEASE"},
                                        held_out_data=os.path.relpath(prop, r.d))
        (r.d / "toy.py").write_text(sf.TOY.replace("POWER", "0.9").replace("TESTED", "None"))
        r.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
        sf.cmd_test(r, A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(r, A(what="working-data", by="agent:analyst"))
        sf.cmd_registration(r, A(by=person, evidence=sf.URL, local_practice=True))
        try:
            sf.TODAY = "2026-09-15"
            got = items("waiting-on-a-data-release", "studies/RELEASE")
            check("a registered study whose release cannot be out yet appears once, with the cut-off, the periods the plan needs from the "
                  "metadata's cadence and how many have not ended", len(got) == 1 and got[0]["details"]["cut_off"] == "2026-07-31"
                  and got[0]["details"]["periods_needed"] == 3 and got[0]["details"]["periods_not_ended"] == 2
                  and "the release after 2026-07-31: 2 of 3 monthly period(s)" in got[0]["wanted"] and "2026-11-01" in got[0]["next_step"]["do"])
            sf.TODAY = "2026-11-27"
            check("and leaves when the last period has ended", not items("waiting-on-a-data-release", "studies/RELEASE"))
        finally:
            sf.TODAY = None

        # a forecast (factory version 0.62.0): it waits on the calendar, not on a person, until its scoring date; then on the coordinating agent
        try:
            sf.TODAY = "2026-12-09"
            wsf = tmp / "wsf"
            (wsf / "studies").mkdir(parents=True)
            (wsf / "tracking-issues.yaml").write_text("studies/FORECAST: 5\n")
            fc = sf._forecast_study(wsf / "studies", "FORECAST")
            sf._to_registration(fc)
            sf.TODAY = "2032-01-14"
            w = waiting([wsf], sf.FACTORY)
            got = [i for gr in w["groups"] if gr["path"] == "studies/FORECAST" for i in gr["items"]]
            check("0.62 a registered forecast before its scoring date waits on the calendar, until that day, and on no person: the heading "
                  "counts it as on nobody and its tracking issue is not waiting on a person (no label)",
                  [i["what"] for i in got] == ["waiting-on-the-calendar"] and got[0]["who"] == "the calendar"
                  and got[0]["details"]["scoring_date"] == "2032-01-15" and "2032-01-15" in got[0]["wanted"]
                  and "What waits, and on whom: 1 item(s), 0 on a person" in in_words(w) and w["tracking_issues"][0]["waiting"] is False)
            sf.TODAY = "2032-01-15"
            got = [i for gr in waiting([wsf], sf.FACTORY)["groups"] if gr["path"] == "studies/FORECAST" for i in gr["items"]]
            check("0.62 and leaves the calendar on the scoring date: the item stays, for the coordinating agent to unblind it once",
                  [i["what"] for i in got] == ["scoring-date-come"] and got[0]["who"] == "agent:coordinating"
                  and "the scoring date has come: unblind the held-out data once" in got[0]["wanted"] and "unblind" in got[0]["next_step"]["command"])
            sf.cmd_unblind(fc, A(test="held-out", by="agent:coordinating"))
            check("0.62 and leaves the list once it is scored",
                  not [i for gr in waiting([wsf], sf.FACTORY)["groups"] if gr["path"] == "studies/FORECAST" for i in gr["items"]])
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
            g("checkout", "-q", "-b", "registration/M")
            m = sf._fresh(repo / "studies", "MERGED", start=A(id="MERGED", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(m, A(what="simulation-study", by="agent:analyst"))
            sf.cmd_test(m, A(what="working-data", by="agent:analyst"))
            sf.cmd_request_registration(m, A(by="agent:coordinating"))
            g("add", "-A"), g("commit", "-q", "-m", "registration request")
            head = sha()
            g("checkout", "-q", "main")
            g("merge", "-q", "--no-ff", "-m", "Merge the registration request", "registration/M")
            merge = sha()
            rec = tmp / "record.json"
            rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                       "merged": True, "merge_commit": merge, "base": "main", "merged_by": "octo-responsible-scientist",
                                       "approved": [{"login": "octo-responsible-scientist", "commit_id": head}]}))
            route = sf.Study.default_route
            sf.Study.default_route = None
            try:
                sf.cmd_registration(m, A(by="platform:github", record_merge=merge, platform_record=str(rec), evidence=None))
                g("add", "-A"), g("commit", "-q", "-m", "record the registration")
                got = [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "registration-merged-not-checked"]
                check("a registration merged and not verified appears once, standing as a merge found, not re-checked now, with the command "
                      "that asks GitHub", len(got) == 1 and got[0]["standing"].startswith(sf.MERGE_FOUND) and NOT_RECHECKED in got[0]["standing"]
                      and "verify-acts --study studies/MERGED" in got[0]["next_step"]["command"])
                check("its request is no longer listed as waiting to be merged",
                      not [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "registration-request-not-merged"])
                with contextlib.suppress(Refused):
                    sf.cmd_unblind(m, A(test="held-out", by="agent:coordinating"))
                got = [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "unblinding-refused"]
                check("an unblinding refused because GitHub could not be asked appears once, with the token as the way on, nothing used up",
                      len(got) == 1 and got[0]["details"]["result"] == sf.NOT_CHECKED and "GH_TOKEN=YOUR-READ-TOKEN" in got[0]["next_step"]["command"]
                      and "unblind --study studies/MERGED" in got[0]["next_step"]["command"] and not m.last("unblinding.started"))
                sf.PLATFORM_CALL = sf._stand_in_platform(m, "registration", merge, head)
                got = waiting([repo], sf.FACTORY)
                check("asked now and confirmed (a stand-in's answer, in this self-test only), the registration is verified and the item leaves",
                      not [i for gr in got["groups"] for i in gr["items"] if i["what"] == "registration-merged-not-checked"])
                sf.cmd_unblind(m, A(test="held-out", by="agent:coordinating"))
                check("and once the unblinding is made, the refused unblinding leaves too",
                      not [i for gr in waiting([repo], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "unblinding-refused"])
            finally:
                sf.PLATFORM_CALL = sf._dead_platform
                sf.Study.default_route = route
        else:
            check("git is needed for the merged-registration checks", False)

        # exploratory studies: a reviewed preliminary result with no decision, try-something-else, and an expert
        xw = tmp / "xw"
        (xw / "studies").mkdir(parents=True)
        x = _exploration_to_review(tmp, xw)
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]]
        sw = [i for i in got if i["what"] == "decision-wanted"]
        check("a reviewed preliminary result with no decision appears once, for a person, who tells the agent; the step is the agent's command that records "
              "their words, standing told the agent, with the path from the workspace and the preliminary result's checksum",
              len(sw) == 1 and sw[0]["who"] == "people" and "tells the coordinating agent" in sw[0]["next_step"]["do"]
              and "standing `told the agent`" in sw[0]["next_step"]["do"]
              and f"told-the-agent --exploration explorations/X1 " in sw[0]["next_step"]["command"] and "--told-by" in sw[0]["next_step"]["command"]
              and f"--read-preliminary-result {sf.sha_file(x.d / 'preliminary-result.json')}" in sw[0]["next_step"]["command"] and len(got) == 1)
        (xw / TRACKING).write_text("explorations/X1: 14\n")
        w = waiting([xw], sf.FACTORY)
        check("with tracking-issues.yaml, the group names its issue, the step opens it, and the issue is listed as waiting",
              w["groups"][0]["tracking_issue"]["number"] == 14 and w["groups"][0]["items"][0]["next_step"]["open"].endswith("/issues/14")
              and w["tracking_issues"] == [{"workspace": str(xw.resolve()), "path": "explorations/X1", "number": 14,
                                            "url": "https://github.com/example-org/example-studies/issues/14", "waiting": True,
                                            "kind": "exploration", "stage": "decision"}])
        preliminary_result = sf.sha_file(x.d / "preliminary-result.json")
        explore.cmd_decision(x, XA(by=person, answer="try-something-else", direction="look at the low end of the record", read_preliminary_result=preliminary_result, local_practice=True))
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]]
        check("after try-something-else, the decision is no longer wanted, and the direction waits for an agent to pick it up",
              [i["what"] for i in got] == ["try-something-else-not-picked-up"] and got[0]["details"]["direction"] == "look at the low end of the record")
        explore.cmd_note(x, XA(by="agent:analyst-x", kind="missing", about="the low end", text="Looked at the low end, as asked.", evidence=None))
        check("and leaves once an agent has worked on it", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]])
        w = waiting([xw], sf.FACTORY)
        check("an issue whose work waits on nobody is listed as not waiting, for the label to come off", w["tracking_issues"][0]["waiting"] is False)
        y = _exploration_to_review(tmp, xw, "X2")
        explore.cmd_decision(y, XA(by=person, answer="needs-an-expert", expertise="someone who knows the gauge at low stage",
                                  read_preliminary_result=sf.sha_file(y.d / "preliminary-result.json"), local_practice=True))
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X2"]
        check("a preliminary result that needs an expert appears once, naming the expertise, its standing practice",
              [i["what"] for i in got] == ["expert-wanted"] and "the gauge at low stage" in got[0]["wanted"] and "practice" in got[0]["standing"])
        explore.cmd_decision(y, XA(by=person, answer="not-worth-testing", reason="a shared source of error explains it",
                                  read_preliminary_result=sf.sha_file(y.d / "preliminary-result.json"), local_practice=True))
        check("and leaves once the expert answers", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X2"])

        # a draft in the queue
        pages = xw / QUEUE / "pages"
        pages.mkdir(parents=True)
        page = pages / "a-pitfall.md"
        page.write_text("---\n" + yaml.safe_dump({"type": "pitfall", "title": "A pitfall seen while exploring", "status": "draft",
                                                  "generated": {"by": "selftest-model", "at": "2026-11-20T00:00:00Z"},
                                                  "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"], "by": "agent:curating"}}) + "---\n\n# A pitfall\n")
        (pages.parent / "index.md").write_text("# Drafts waiting for the responsible scientist\n")
        got = [(gr["path"], i) for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if i["what"] == "draft-awaiting-the-responsible-scientist"]
        check("a drafted page appears once, under the exploratory study it was drafted from, for a responsible scientist, since the time it was drafted",
              len(got) == 1 and got[0][0] == "explorations/X1" and got[0][1]["since"] == "2026-11-20T00:00:00Z"
              and got[0][1]["details"]["page"] == "knowledge-queue/pages/a-pitfall.md")
        check("the responsible scientist tells the agent whether to accept it: the step is the agent's command that records their word (told-the-agent)",
              "knowledge.py told-the-agent --queue knowledge-queue --wiki WIKI --page pages/a-pitfall.md" in got[0][1]["next_step"]["command"]
              and "accepted, not signed" in got[0][1]["next_step"]["do"])
        w = waiting([xw], sf.FACTORY)
        check("the oldest group comes first", [gr["path"] for gr in w["groups"]][0] == "explorations/X1")
        page.unlink()
        check("and leaves when the responsible scientist has taken it out of the queue", not [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"]
                                                                               if i["what"] == "draft-awaiting-the-responsible-scientist"])
        both = waiting([ws, xw], sf.FACTORY)
        check("several workspaces are listed together, each group saying its own", {gr["workspace"] for gr in both["groups"]} <= {str(ws.resolve()), str(xw.resolve())}
              and both["workspaces"] == [str(ws.resolve()), str(xw.resolve())])
        text = in_words(waiting([xw], sf.FACTORY))
        check("the plain words say how the standings were asked, and nothing is written into the workspace",
              NOT_RECHECKED in text and not (xw / "waiting.json").exists())
        z = _exploration_to_review(tmp, xw, "X3")
        breach = {"analysis": "A-009", "what": ["a held-out date"]}
        z.add("agent:analyst-x", "held-out.reached", breach)
        got = [i for gr in waiting([xw], sf.FACTORY)["groups"] for i in gr["items"] if gr["path"] == "explorations/X3"]
        check("a spoiled exploratory study appears as blocked, for the analyst to end it as a stop", [i["what"] for i in got] == ["exploration-spoiled"]
              and "--outcome stop" in got[0]["next_step"]["command"])
        explore.cmd_end(z, XA(by="agent:analyst-x", outcome="stop", summary="spoiled: a held-out date reached an analysis"))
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
    """An exploratory study in a workspace, taken to a reviewed preliminary result: started with a year held out, one analysis, a preliminary result, a review."""
    A = explore.A
    x = explore.Exploration(ws / "explorations" / name)
    data = ws / "data" / name / "record.json"
    data.parent.mkdir(parents=True, exist_ok=True)
    data.write_text(json.dumps({"window": {"start": "2024-01-01", "end": "2024-12-31"},
                                "rows": [{"time": f"2024-{m:02d}-15T00:00:00Z", "x": m * 1.0, "y": m * 2.0} for m in range(1, 13)]}))
    request = _file(tmp, f"request-{name}.md", "# Request\n\nDoes y follow x, and where does it not?\n")
    explore._start_typed(x, A(by="agent:analyst-x", request=str(request), id=name, subject=f"record=toy,case={name}",
                           held_out_window="2025-01-01:2025-12-31", working_data=[str(data)], question="Does y follow x?"))
    explore.cmd_reviewer(x, A(by="agent:coordinating-x", reviewer="agent:review-x"))
    explore.cmd_known(x, A(by="agent:analyst-x", bundle=[]))
    (x.d / "analyses").mkdir(exist_ok=True)
    (x.d / "analyses" / "ratio.py").write_text("import json, sys\nrows = json.load(open(sys.argv[1]))['rows']\n"
                                            "print('rows', len(rows))\n")
    explore.cmd_run(x, A(by="agent:analyst-x", argv=["--", "{python}", "analyses/ratio.py", str(data)], why="how many rows there are"))
    preliminary_result = {"estimate": {"none": "the analyses count rows and give no estimate with an interval"}, "summary": {"seems_true": "In 2024 y seems to follow x over twelve months.", "how_strong": "One analysis of one year of working data.",
                        "cannot_settle": "Whether it holds in 2025, which was held out."},
            "what_seems_true": "y seems to follow x over the 2024 rows.", "how_it_was_found": "One analysis of the rows.",
            "evidence": ["A-001"], "choices_that_would_change_it": [], "choices_that_would_not": [], "pitfalls": ["one year only"],
            "proposed_plan": {"question": "Over 2025, does y follow x within five percent?", "quantity_estimated": "the ratio of y to x",
                              "difference_that_matters": "five percent, proposed", "rule_sketch": "supported if the interval lies inside the band"}}
    lf = _file(tmp, f"preliminary-result-{name}.yaml", yaml.safe_dump(preliminary_result, sort_keys=False))
    explore.cmd_preliminary_result(x, A(by="agent:analyst-x", file=str(lf)))
    rv = _file(tmp, f"review-{name}.md", "# Review (exploring)\n\nChecked the log and the analysis. One hole: one year only.\n\n"
               "```points\n- major: one year only, so the ratio may not hold in another\n```\n")
    explore.cmd_review(x, A(by="agent:review-x", verdict="holes-found", file=str(rv), read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json")))
    explore.cmd_told_the_agent(x, A(by="agent:coordinating-x", about="end-reviews", told_by="Throwaway Placeholder",
                                    in_words="enough review rounds, I will weigh the hole", read_preliminary_result=sf.sha_file(x.d / "preliminary-result.json")))
    return x


def _selftest_local_words(tmp: Path, check) -> None:
    """Factory version 0.47.0: in local mode the list speaks of this machine, never of pull requests or tokens, and names the person's one
    short command for each act."""
    A, person = sf.A, "human:throwaway-placeholder"
    lf = sf.local_factory(tmp / "lf")
    ws = tmp / "local-ws"
    (ws / "studies").mkdir(parents=True)
    saved = sf.Study.default_route
    sf.Study.default_route = None
    try:
        s = sf._fresh(ws / "studies", "LOCAL-W")
        sf.cmd_test(s, A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(s, A(what="working-data", by="agent:analyst"))
        sf.cmd_request_registration(s, A(by="agent:coordinating", factory=str(lf)))
        w = waiting([ws], lf)
        got = [i for g in w["groups"] for i in g["items"] if i["what"] == "registration-request-not-merged"]
        text = in_words(w)
        check("0.47 local words: in local mode the registration that waits names `sf.py register`, nothing to fill in",
              len(got) == 1 and got[0]["next_step"]["command"].endswith("sf.py register") and "YOUR-ID" not in got[0]["next_step"]["command"])
        check("0.47 local words: in local mode the standings speak of this machine's ledger, with no token and no GitHub",
              "token" not in w["standings"]["words"] and "GH_TOKEN" not in text and "GitHub" not in text and "record of approvals" in w["standings"]["words"])
        sf.cmd_registration(s, A(by=person, local=True, factory=str(lf)))
        (s.d / "fetch-is-down").write_text("")
        sf.cmd_unblind(s, A(test="held-out", by="agent:coordinating", factory=str(lf)))
        (s.d / "fetch-is-down").unlink()
        failed = [i for g in waiting([ws], lf)["groups"] for i in g["items"] if i["what"] == "unblinding-fetch-failed"]
        sf.cmd_request_retry(s, A(test="held-out", by="agent:coordinating", reason="the provider was down", factory=str(lf)))
        retry = [i for g in waiting([ws], lf)["groups"] for i in g["items"] if i["what"] == "retry-request-not-merged"]
        check("0.47 local words: a failed fetch and its retry, in local mode, speak of no pull request, and the retry names `sf.py retry-unblinding`",
              len(failed) == 1 and "pull request" not in json.dumps(failed) and len(retry) == 1 and "pull request" not in json.dumps(retry)
              and retry[0]["next_step"].get("command", "").endswith("sf.py retry-unblinding"))
    finally:
        sf.Study.default_route = saved


def _selftest_two_vocabularies(tmp: Path, check) -> None:
    """Factory version 0.48.0: the list a person reads names the acts and the stages in the scientist's words, and shows no item id; the
    JSON keeps the factory's names, which scripts read."""
    A = sf.A
    lf = sf.local_factory(tmp / "lf48")
    ws = tmp / "ws48"
    (ws / "studies").mkdir(parents=True)
    saved = sf.Study.default_route
    sf.Study.default_route = None
    try:
        s = sf._fresh(ws / "studies", "WORDS-W")
        sf.cmd_test(s, A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(s, A(what="working-data", by="agent:analyst"))
        sf.cmd_request_registration(s, A(by="agent:coordinating", factory=str(lf)))
        w = waiting([ws], lf)
        text = in_words(w)
        check("0.48 words: the list names the act waiting as registering the plan, the stage in words, and shows no item id",
              "Registering the plan:" in text and "registering the plan (it waits on you)" in text and "registration-request-not-merged" not in text
              and "responsible-scientist" not in text and "ledger" not in text)
        check("0.48 words: the JSON keeps the factory's names for the item and the stage",
              [i["what"] for g in w["groups"] for i in g["items"]] == ["registration-request-not-merged"] and w["groups"][0]["stage"] == "register")
    finally:
        sf.Study.default_route = saved
