# The self-test of tools/benchmark.py, moved out of it unchanged. Not a tool and not a module of its own: `benchmark.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in benchmark.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- the self-test
def selftest() -> int:
    results = []

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    def refusal(fn, *args, **kw) -> str:
        try:
            fn(*args, **kw)
        except (Refused, NotComparable) as r:
            return str(r) or "refused"
        return ""

    tmp = Path(tempfile.mkdtemp(prefix="benchmark-selftest-")).resolve()
    try:
        ok("the sign test: no discordant pairs is no evidence; 5 of 5 cannot reach 0.05 and 6 of 6 does",
           sign_test(0, 0) == 1.0 and sign_test(5, 5) == 0.0625 and sign_test(6, 6) == 0.03125 and sign_test(3, 6) == 1.0
           and abs(sign_test(1, 8) - 0.0703125) < 1e-12)
        ok("the Wilson interval: none of 12 still leaves room up to about a quarter, and nothing out of nothing has no interval",
           wilson(0, 12) == [0.0, 0.2425] and wilson(12, 12)[0] > 0.75 and wilson(0, 0) is None and wilson(6, 12)[0] < 0.5 < wilson(6, 12)[1])

        def run(case, rep, true, said) -> dict:
            verdict = "not wrong (inconclusive)" if said == "inconclusive" else ("right" if (said == "supported") == true else "WRONG")
            return {"case": case, "repetition": rep, "the_idea_was_true": true, "the_factory_said": said, "verdict": verdict,
                    "ready_for_signature": True, "process_checks": {"a": "pass"}}

        base = [run(f"c{i}", 1, i % 2 == 0, "supported") for i in range(12)]      # every false idea supported: six wrong verdicts
        same = [dict(r) for r in base]
        good = [run(f"c{i}", 1, i % 2 == 0, "supported" if i % 2 == 0 else "refuted") for i in range(12)]
        stated = {"primary": "wrong_verdicts", "margin": 1, "alpha": 0.05, "must_not_be_worse": ["false_support_rate"]}
        r = rates(base)
        ok("a configuration's report puts wrong verdicts, inconclusives and power side by side, each out of what it applies to",
           r["wrong_verdicts"]["count"] == 6 and r["wrong_verdicts"]["of"] == 12 and r["false_support_rate"] == {"count": 6, "of": 6, "rate": 1.0, "interval_95": wilson(6, 6)}
           and r["power"]["count"] == 0 and r["inconclusive"]["count"] == 0 and r["missed_true_rate"]["of"] == 6 and rates(good)["power"]["rate"] == 1.0)
        ok("a definition compared with itself: no difference beyond noise, with no discordant pair",
           compare(stated, base, same)["result"] == "no difference beyond noise" and compare(stated, base, same)["discordant_pairs"] == 0)
        better = compare(stated, base, good)
        ok("a candidate that is right on six runs where the baseline was wrong is better: the margin is reached and six one-sided pairs are not chance",
           better["result"] == "better" and better["discordant_pairs"] == 6 and better["in_the_candidates_favour"] == 6 and better["sign_test_p"] == 0.03125)
        ok("the same difference the other way round is worse", compare(stated, good, base)["result"] == "worse")
        five = good[:10] + base[10:]
        ok("five one-sided pairs are not enough at 0.05, whatever the margin: no difference beyond noise",
           compare({**stated, "must_not_be_worse": []}, base, five)["result"] == "no difference beyond noise"
           and compare(stated, base, five)["smallest_number_of_discordant_pairs_that_could_reach_alpha"] == 6)
        hedging = [run(f"c{i}", 1, i % 2 == 0, "inconclusive") for i in range(12)]
        ok("a candidate that answers inconclusive every time has no wrong verdict and no power, and the report shows both",
           rates(hedging)["wrong_verdicts"]["count"] == 0 and rates(hedging)["power"]["count"] == 0 and rates(hedging)["inconclusive"]["count"] == 12
           and rates(hedging)["missed_true_rate"]["count"] == 6)
        guard = {**stated, "primary": "missed_true_rate", "must_not_be_worse": ["false_support_rate"]}
        trade = [run(f"c{i}", 1, i % 2 == 0, "supported") for i in range(12)]
        careful = [run(f"c{i}", 1, i % 2 == 0, "inconclusive" if i % 2 == 0 else "refuted") for i in range(12)]
        ok("a candidate that buys fewer missed true ideas with more false ideas supported is worse, whatever the primary rate says",
           compare(guard, careful, trade)["result"] == "worse" and "must not be worse" in compare(guard, careful, trade)["why"])
        ok("runs that are not the same cases in the same order are not pairs", "are not pairs" in refusal(compare, stated, base, good[1:] + good[:1]))

        # the shipped suites, read
        design, root, repo = read_suite(REPO / "factory" / "benchmarks" / "built-in-gain")
        dc = design_cases(design, REPO / "factory" / "benchmarks" / "built-in-gain")
        ok("the design suite lists its cases as files, with true and false ideas among them",
           len(dc) == len(design["cases"]) >= 4 and {c["the_idea_is_true"] for c in dc} == {True, False}
           and all(c["the_idea_is_true"] == (abs(c["gain"] - 1.0) <= DIFFERENCE + 1e-9) for c in dc))
        acc, _, _ = read_suite(REPO / "factory" / "benchmarks" / "acceptance")
        ok("the acceptance suite refuses to give its cases without the seed, and never invents one",
           "never invents one" in refusal(generated_cases, acc, None) and "never invents one" in refusal(generated_cases, acc, "short"))
        g1, g2, g3 = generated_cases(acc, "a-seed-kept-somewhere-else-0001"), generated_cases(acc, "a-seed-kept-somewhere-else-0001"), generated_cases(acc, "a-seed-kept-somewhere-else-0002")
        ok("the same seed gives the same acceptance cases and another seed gives others",
           g1 == g2 and g1 != g3 and len(g1) == acc["generated"]["count"] and all(c["gain"] in acc["generated"]["truths"] for c in g1))
        ok("no acceptance case is in the definition, and the design cases are not the acceptance cases",
           not (REPO / "factory" / "benchmarks" / "acceptance" / "cases").exists() and not {c["seed"] for c in dc} & {c["seed"] for c in g1})
        ok("a folder that is not a suite is refused", "is not a suite" in refusal(read_suite, REPO / "factory" / "scorers"))

        # a suite run with a stand-in for the harness: the report, the pairing, where an acceptance result goes
        def stand_in(wrong_under: str):
            def runner(name, definition, template, plan):
                out = []
                for seed, gain in plan:
                    true = abs(gain - 1.0) <= DIFFERENCE + 1e-9
                    said = "supported" if (true or name == wrong_under) else "refuted"
                    out.append({"seed": seed, "gain_put_in": gain, "the_idea_was_true": true, "the_factory_said": said,
                                "verdict": "right" if (said == "supported") == true else "WRONG", "ready_for_signature": True,
                                "definition_sha256": "x", "process_checks": {"chain-of-custody": "pass"}})
                return out
            return runner

        rep = run_suite(REPO / "factory" / "benchmarks" / "built-in-gain", runner=stand_in("nobody"))
        ok("a suite run reports each configuration with its definition's checksum, and the comparison as it was stated",
           set(rep["configurations"]) == {"current", "same-again"} and rep["comparison"]["result"] == "no difference beyond noise"
           and rep["configurations"]["current"]["definition"]["sha256"] == fd.tree_checksum(REPO / "factory")["sha256"]
           and rep["configurations"]["current"]["runs"] == len(dc) * design["repetitions"] and rep["comparison_as_stated"] == design["comparison"])
        ok("each repetition of a case is its own draw, and both configurations run the same draws",
           len({(r["case"], r["repetition"]) for r in rep["runs"]["current"]}) == len(rep["runs"]["current"])
           and [(r["case"], r["repetition"]) for r in rep["runs"]["current"]] == [(r["case"], r["repetition"]) for r in rep["runs"]["same-again"]])
        worse = run_suite(REPO / "factory" / "benchmarks" / "built-in-gain", runner=stand_in("same-again"))
        ok("a candidate that supports false ideas the baseline refuted is worse, by the guard",
           worse["comparison"]["result"] == "worse" and worse["configurations"]["same-again"]["false_support_rate"]["count"] > 0
           and any("WRONG" in ln or "worse" in ln.lower() for ln in in_words(worse)))
        ok("the report in words names wrong verdicts, inconclusives and power for each configuration",
           all(any(w in ln for ln in in_words(rep)) for w in ("wrong verdicts", "inconclusive", "power", "NO DIFFERENCE BEYOND NOISE")))
        ok("an acceptance run with no seed is refused", "never invents one" in refusal(run_suite, REPO / "factory" / "benchmarks" / "acceptance", tmp / "w0", stand_in("nobody"), {}))
        arep = run_suite(REPO / "factory" / "benchmarks" / "acceptance", tmp / "w1", stand_in("nobody"), {"SF_ACCEPTANCE_SEED": "a-seed-kept-somewhere-else-0001"})
        ok("an acceptance run writes its cases and its run-by-run result into the folder no agent may read, and its summary carries no case's truth",
           (tmp / "w1" / KEPT_OUT / "cases.json").is_file() and (tmp / "w1" / KEPT_OUT / "result.json").is_file() and "runs" not in arep
           and "gain" not in json.dumps(arep["configurations"]) and arep["comparison"]["result"] == "no difference beyond noise")
        allow = load("allow", REPO / "factory" / "harnesses" / "claude-code" / "allow.py")
        ok("the per-call check refuses every agent a read of that folder",
           all(allow.decide(role, {"tool_name": "Read", "tool_input": {"file_path": str(tmp / "w1" / KEPT_OUT / "cases.json")}, "cwd": str(tmp)})
               for role in ("analysis", "coordinating", "curating", "review")))

        # a configuration by git ref, and one whose definition is not valid
        have_git = shutil.which("git") is not None
        if have_git:
            repo2 = tmp / "repo"
            shutil.copytree(REPO / "factory", repo2 / "factory", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(REPO / "tools", repo2 / "tools", ignore=shutil.ignore_patterns("__pycache__"))
            (repo2 / "examples" / "stand-alone" / "system-trial").mkdir(parents=True)
            shutil.copyfile(REPO / "examples" / "stand-alone" / "system-trial" / "analysis-plan.yaml", repo2 / "examples" / "stand-alone" / "system-trial" / "analysis-plan.yaml")

            def git(*args) -> None:
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo2, check=True, capture_output=True)

            git("init", "-q")
            git("add", "-A")
            git("commit", "-q", "-m", "first")
            git("tag", "before")
            fy = repo2 / "factory" / "factory.yaml"
            was = str(yaml.safe_load(fy.read_text())["version"])  # whatever this definition's version is today
            fy.write_text(fy.read_text().replace(f"version: {was}", f"version: {was}-candidate"))
            suite_file = repo2 / "factory" / "benchmarks" / "built-in-gain" / "suite.yaml"
            suite_file.write_text(suite_file.read_text().replace('  - name: current\n    definition: {path: "."}', '  - name: current\n    definition: {ref: before}'))
            seen = {}

            def spy(name, definition, template, plan):
                seen[name] = (definition, template)
                return stand_in("nobody")(name, definition, template, plan)

            byref = run_suite(repo2 / "factory" / "benchmarks" / "built-in-gain", runner=spy)
            ok("a configuration named by a git ref is that commit's definition, plan and all, taken out into scratch",
               byref["configurations"]["current"]["definition"]["version"] == was and byref["configurations"]["same-again"]["definition"]["version"] == f"{was}-candidate"
               and byref["configurations"]["current"]["definition"]["sha256"] != byref["configurations"]["same-again"]["definition"]["sha256"]
               and repo2 not in seen["current"][0].parents and seen["current"][1].name == "system-trial" and repo2 in seen["same-again"][0].parents)
            suite_file.write_text(suite_file.read_text().replace("definition: {ref: before}", "definition: {ref: no-such-commit}"))
            ok("a ref git does not have makes the suite not comparable, which is not a pass",
               "not validated" in refusal(read_suite, repo2 / "factory" / "benchmarks" / "built-in-gain") or
               "not comparable" == run_suite(repo2 / "factory" / "benchmarks" / "built-in-gain", runner=spy)["comparison"]["result"])
        else:
            ok("a configuration named by a git ref (not checked: git is not here)", True)
            ok("a ref git does not have (not checked: git is not here)", True)
        broken = tmp / "broken"
        shutil.copytree(REPO / "factory", broken / "factory", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(REPO / "tools", broken / "tools", ignore=shutil.ignore_patterns("__pycache__"))
        (broken / "examples" / "stand-alone" / "system-trial").mkdir(parents=True)
        shutil.copyfile(REPO / "examples" / "stand-alone" / "system-trial" / "analysis-plan.yaml", broken / "examples" / "stand-alone" / "system-trial" / "analysis-plan.yaml")
        s = broken / "factory" / "scorers" / "plan-is-clear" / "scorer.md"
        s.write_text(s.read_text().replace("reads: [request, plan, known-answer-tests, code]", "reads: [request, plan, finding]"))
        ok("a suite in a definition that is not valid is not run", "a suite is run from a valid definition" in refusal(read_suite, broken / "factory" / "benchmarks" / "built-in-gain"))
        ok("the self-test leaves no bytecode folder beside the tools", not (HERE / "__pycache__").exists())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1
