# The self-test of tools/report.py, moved out of it unchanged. Not a tool and not a module of its own: `report.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in report.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- self-test
def selftest() -> int:
    results = []

    def check(name: str, ok) -> None:
        results.append((name, bool(ok)))

    A, XA, person = sf.A, explore.A, "human:throwaway-placeholder"
    sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL = "selftest-model", sf.PRACTICE, sf._dead_platform
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        t = Path(t).resolve()
        ws = t / "ws"
        (ws / "studies").mkdir(parents=True)
        empty = report(ws, sf.FACTORY)
        check("an empty workspace gives a report that counts nothing and still says why it scores nothing",
              not empty["studies"] and not empty["explorations"] and WHY_NO_SCORE in markdown(empty) and all(v == 0 for v in empty["totals"]["by_outcome"].values()))
        check("with no cost in any log, the report says plainly that none was recorded", NO_COST in markdown(empty) and empty["totals"]["cost_by_stage"] is None)
        # a study taken through the unblinding to its sign-off, in practice, with a cost on one agent event
        s = sf._fresh(ws / "studies", "DONE", start=A(id="DONE", question=sf.PLAN["question"], by="agent:coordinating"))
        s.cost = {"input_tokens": 1000, "output_tokens": 200}
        sf.cmd_test(s, A(what="simulation-study", by="agent:analyst"))
        s.cost = {"input_tokens": 500, "cost_usd": 0.02}
        sf.cmd_test(s, A(what="working-data", by="agent:analyst"))
        s.cost = None
        sf.cmd_request_registration(s, A(by="agent:coordinating"))
        sf.cmd_registration(s, A(by=person, evidence=sf.URL, local_practice=True))
        sf.cmd_unblind(s, A(test="held-out", by="agent:coordinating", local_practice=True))
        (t / "finding.md").write_text(sf.PRACTICE_WORDS + "\n\n" + sf.HS + " The gain clearly holds.\n")
        sf.cmd_attach(s, A(by="agent:analyst", file=str(t / "finding.md")))
        sf._result_page(s, t)  # the result page, written at the finding step (factory version 0.49.0)
        (t / "v.md").write_text("APPROVE")
        sf.cmd_review(s, A(by="agent:review", verdict="approve", file=str(t / "v.md")))
        sf.cmd_request_sign_off(s, A(by="agent:coordinating", decision="signed", anchor=sf._posted(s), comment=None, evidence=None))
        sf.cmd_sign_off(s, A(by=person, evidence=sf.URL, decision="signed", anchor=sf._posted(s), comment=None, local_practice=True))
        # a study refuted, and a study closed before any unblinding
        r = sf._fresh(ws / "studies", "REFUTED", start=A(id="REFUTED", question=sf.PLAN["question"], by="agent:coordinating"))
        (r.d / "toy.py").write_text((r.d / "toy.py").read_text().replace('json.dump({"value": 1.02}, open(out, "w"))', 'json.dump({"value": 1.5}, open(out, "w"))', 1))
        sf.cmd_test(r, A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(r, A(what="working-data", by="agent:analyst"))
        sf.cmd_registration(r, A(by=person, evidence=sf.URL, local_practice=True))
        sf.cmd_unblind(r, A(test="held-out", by="agent:coordinating", local_practice=True))
        early = sf._fresh(ws / "studies", "EARLY", start=A(id="EARLY", question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_close(early, A(by="agent:coordinating", outcome="answered-by-existing-knowledge", cite="https://example.invalid/finding", comment=None))
        pending = sf._fresh(ws / "studies", "PENDING", start=A(id="PENDING", question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(pending, A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(pending, A(what="working-data", by="agent:analyst"))
        sf.cmd_request_registration(pending, A(by="agent:coordinating"))
        # exploratory studies: one waiting on a decision, one ended as a preliminary result noted
        x1 = waiting._exploration_to_review(t, ws, "X1")
        x2 = waiting._exploration_to_review(t, ws, "X2")
        explore.cmd_decision(x2, XA(by=person, answer="not-worth-testing", reason="a shared source of error explains it",
                                   read_preliminary_result=sf.sha_file(x2.d / "preliminary-result.json"), local_practice=True))
        rep = report(ws, sf.FACTORY)
        by = rep["totals"]["by_outcome"]
        check("studies and exploratory studies are counted by outcome: supported, refuted, stopped, no outcome yet, and a preliminary result noted",
              (by["supported"], by["refuted"], by["stopped"], by["preliminary result noted (not worth testing)"], by["no outcome yet"]) == (1, 1, 1, 1, 2))
        check("and by stage", rep["totals"]["by_stage"].get("exploring: decision") == 1 and rep["totals"]["by_stage"].get("confirming: registration") == 1
              and rep["totals"]["by_stage"].get("confirming: closed") == 1)
        done = next(x for x in rep["studies"] if x["id"] == "DONE")
        check("a study's periods run in the order of its stages, each from its first event, and the last says so far",
              [p["stage"] for p in done["periods"]] == ["ask and plan", "test", "register (waiting on people)", "unblind", "review", "sign off (waiting on people)",
                                                       "learn and close"] and done["periods"][-1]["so_far"] and not done["periods"][0]["so_far"])
        check("the time waiting on a person is the registration and the sign-off requests' time, and nothing else",
              done["waiting_on_a_person_seconds"] == sum(p["seconds"] for p in done["periods"] if p["stage"].endswith("(waiting on people)")))
        check("the models recorded at each stage are counted, and the factory's declared models are shown beside them",
              done["models"]["test"] == {"selftest-model": 2} and set(rep["totals"]["models_declared"]) == {"analyst", "coordinating", "curating", "review"})
        check("the cost declared on agent events is summed by stage, and only those events count",
              done["cost"] == {"test": {"input_tokens": 1500, "output_tokens": 200, "cost_usd": 0.02}}
              and rep["totals"]["cost_by_stage"] == {"study: test": {"input_tokens": 1500, "output_tokens": 200, "cost_usd": 0.02}}
              and "proven by nothing" in rep["totals"]["cost_note"])
        check("the overclaiming warning of the finding is counted", done["overclaiming"] >= 1 and rep["totals"]["overclaiming"]["studies"] >= 1)
        check("every check of the factory is summarised by result, pending kept apart from pass",
              "chain-of-custody" in rep["totals"]["checks"] and sum(rep["totals"]["checks"]["chain-of-custody"].values()) == len(rep["studies"])
              and "overclaiming-in-preliminary-results" in rep["totals"]["checks"])
        x1r = next(x for x in rep["explorations"] if x["id"] == "X1")
        check("an exploratory study waiting on a decision counts its time waiting, up to now", x1r["stage"] == "decision" and x1r["outcome"] == "no outcome yet"
              and x1r["periods"][-1]["so_far"])
        md = markdown(rep)
        check("the Markdown says first why it scores nothing, and has no score or ranking in it",
              md.splitlines()[2] == WHY_NO_SCORE and "rank" not in md.replace(WHY_NO_SCORE, "").lower() and "score" not in md.replace(WHY_NO_SCORE, "").lower())
        page = html_page(rep)
        check("the HTML page is one file: no script, no link to anything, its figures as tables", page.startswith("<!DOCTYPE html>") and "<script" not in page
              and "href=" not in page and "src=" not in page and page.count("<table>") == len(tables(rep)) - sum(1 for h in tables(rep) if not h[3]))
        cli = sf.subprocess.run([sys.executable, str(Path(__file__).resolve()), "--workspace", str(ws), "--json"], capture_output=True, text=True,
                                env={k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN", "SF_PLATFORM_TOKEN")})
        got = json.loads(cli.stdout) if cli.returncode == 0 else {}
        check("the command prints the JSON its docstring documents", got.get("schema") == SCHEMA
              and set(got) == {"schema", "made_at", "workspace", "definition", "why_no_score", "studies", "explorations", "totals"})
        out, page_file = t / "report.md", t / "report.html"
        cli = sf.subprocess.run([sys.executable, str(Path(__file__).resolve()), "--workspace", str(ws), "--out", str(out), "--html", str(page_file)],
                                capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")})
        check("--out and --html write the two files, and nothing is written into the workspace",
              cli.returncode == 0 and out.read_text().startswith("# What this workspace did") and "<table>" in page_file.read_text()
              and not list(ws.glob("report*")))
        md = markdown(rep)
        check("0.48 words: the page names the stages and outcomes in the scientist's words, with no checksum, while the JSON keeps the "
              "factory's names", "confirming: registering the plan (it waits on you)" in md and "exploring: is it worth testing?" in md
              and "| registration |" not in md and "sha256" not in md and "sha256" not in page
              and rep["totals"]["by_stage"].get("confirming: registration") == 1)
        _ = x1
    failed = [n for n, ok in results if not ok]
    for n, ok in results:
        print(("PASS  " if ok else "FAIL  ") + n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1
