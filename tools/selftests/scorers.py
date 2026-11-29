# The self-test of tools/scorers.py, moved out of it unchanged. Not a tool and not a module of its own: `scorers.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in scorers.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- the self-test
def selftest() -> int:
    results = []

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    def refuses(fn, *args, **kw) -> str:
        try:
            fn(*args, **kw)
        except Refused as r:
            return str(r) or "refused"
        return ""

    tmp = Path(tempfile.mkdtemp(prefix="scorers-selftest-")).resolve()
    quiet, stdout = open("/dev/null", "w"), sys.stdout
    try:
        A = sf.A
        sf.Study.default_model = "selftest-model"  # every agent event of the studies this self-test builds
        sf.Study.default_route = sf.PRACTICE  # and they are practice studies: their locks are typed
        own = scorers_of(FACTORY)
        judges = sorted(n for n, s in own.items() if s.get("type") == "judge")
        ok("this definition has deterministic scorers and judges, and every judge reads nothing written after an opening",
           len(judges) >= 2 and len(own) - len(judges) == 10 and all(judge_of(FACTORY, n)["reads"] for n in judges))
        ok("a deterministic scorer is not judged by a model", "deterministic scorer" in refuses(judge_of, FACTORY, "chain-of-custody"))
        # a definition whose judge was edited to read the finding: refused here too, whatever the validator said
        leaky = tmp / "leaky"
        shutil.copytree(FACTORY, leaky, ignore=shutil.ignore_patterns("__pycache__"))
        f = leaky / "scorers" / "plan-is-clear" / "scorer.md"
        f.write_text(f.read_text().replace("reads: [request, plan, known-answer-tests, code]", "reads: [request, plan, finding, opening-outcome]"))
        ok("a judge whose file says it reads the finding gets no packet", "never reads anything written after an opening" in refuses(judge_of, leaky, "plan-is-clear"))

        # ---- a study taken through an opening, with everything a judge must not see sitting in it
        sys.stdout = quiet
        request = tmp / "asked.md"
        request.write_text("# Request\n\nIs the gain within ten percent of one? I care about ten percent because the instrument is specified to that.\n")
        study = sf._fresh(tmp / "studies", "STUDY-J", start=A(id="STUDY-J", question=sf.PLAN["question"], by="human:tester", request=str(request)))
        sf._to_lock(study)
        before = Run("study", study.d)
        plan_as_locked = study.plan_path.read_bytes()
        sys.stdout = stdout
        early = build_packet(FACTORY, "plan-is-clear", before, tmp / "packet-early")
        ok("before any opening a packet holds the request, the plan, the receipts of the tests and the code the plan binds",
           {m["kind"] for m in early["material"]} == {"request", "plan", "known-answer-tests", "code"} and not early["run"]["held_out_data_opened"])
        code_in = {m["file"]: m["sha256"] for m in early["material"] if m["kind"] == "code"}
        ok("the plan's judge is given the method's code, each file by the checksum the tests bound, so it can see what a setting does",
           code_in == {"material/code/study/toy.py": sf.sha_file(study.d / "toy.py")} and (tmp / "packet-early" / "material" / "code" / "study" / "toy.py").is_file())
        made = (tmp / "packet-early" / "packet.json").read_text() + (tmp / "packet-early" / "JUDGE.md").read_text()
        ok("a packet names no place outside itself: not the run's folder, not the definition's, not where a file came from",
           str(tmp) not in made and str(study.d) not in made and str(FACTORY) not in made and '"directory"' not in made and '"from"' not in made)
        rubric = judge_of(FACTORY, "plan-is-clear")["rubric"]
        ok("the plan's rubric says when two readings are two analyses and when they are loose ends",
           "select different data, or compute a different number, it is `two-analyses`" in rubric
           and "differ only in how something is described" in rubric and "`loose-ends`" in rubric)
        sys.stdout = quiet
        sf.cmd_open_held_out(study, A(test="held-out", by="agent:coordinating"))
        finding = tmp / "finding.md"
        finding.write_text(sf.PRACTICE_WORDS + "\n\n# Finding\n\nSECRET-OUTCOME: the interval lies between 0.98 and 1.06, so the idea is supported.\n")
        sf.cmd_attach(study, A(by="agent:analysis", file=str(finding)))
        review = tmp / "review.md"
        review.write_text("# Review\n\nSECRET-OUTCOME: checked the finding against the receipt; the idea is supported.\n")
        sf.cmd_review(study, A(by="agent:review", verdict="approve", file=str(review)))
        sys.stdout = stdout
        after = Run("study", study.d)
        ok("the study now holds an opening, its receipt, a finding and a review written after it",
           after.first_opening is not None and (study.d / "receipts" / "held-out.json").is_file() and any((study.d / "finding").iterdir())
           and any(e["kind"] == "review.verdict" for e in after.events))
        late = build_packet(FACTORY, "plan-is-clear", after, tmp / "packet-late")
        text = b"".join(p.read_bytes() for p in (tmp / "packet-late").rglob("*") if p.is_file())
        held_out_receipt = (study.d / "receipts" / "held-out.json").read_bytes()
        ok("a packet made after the opening holds the same four kinds, each file by a checksum recorded before the opening",
           {m["kind"] for m in late["material"]} == {"request", "plan", "known-answer-tests", "code"}
           and {m["sha256"] for m in late["material"]} == {m["sha256"] for m in early["material"]} and late["run"]["held_out_data_opened"])
        ok("the packet holds nothing written after the opening: not the finding, not the review, not the opening's receipt, not a later line of the log",
           b"SECRET-OUTCOME" not in text and held_out_receipt not in text and b"opening.started" not in text and b"opening.finished" not in text
           and b"finding.attached" not in text and not any("held-out" in m["file"] for m in late["material"]))
        ok("and it says what it left out: the receipt of the opening",
           any("held-out.json" in x["what"] for x in late["left_out"]))
        # a judge that reads the log gets it only up to the opening
        logj = leaky / "scorers" / "plan-is-clear" / "scorer.md"
        logj.write_text(f.read_text().replace("reads: [request, plan, finding, opening-outcome]", "reads: [pre-lock-log, review-before-opening]"))
        cut = build_packet(leaky, "plan-is-clear", after, tmp / "packet-log")
        logtext = (tmp / "packet-log" / "material" / "pre-lock-log" / "study-log-before-any-opening.jsonl").read_text()
        ok("the log enters a packet only up to the line before the first opening, and the packet says which lines were left out",
           "lock.recorded" in logtext and "opening.started" not in logtext and "finding.attached" not in logtext and "review.verdict" not in logtext
           and len(logtext.splitlines()) == after.first_opening and any("written from the first opening on" in x["why"] for x in cut["left_out"])
           and any(x["what"] == "review-before-opening" for x in cut["left_out"]))
        # the plan rewritten after the opening: on disk, and not in the packet
        study.plan_path.write_bytes(plan_as_locked + b"\n# SECRET-OUTCOME: rules loosened after seeing the result\n")
        edited = build_packet(FACTORY, "plan-is-clear", Run("study", study.d), tmp / "packet-edited")
        ok("a plan edited after the opening is left out, because its checksum is not one recorded before the opening",
           "plan" not in {m["kind"] for m in edited["material"]} and any(x["what"].startswith("plan") and "changed or written afterwards" in x["why"] for x in edited["left_out"])
           and b"SECRET-OUTCOME" not in b"".join(p.read_bytes() for p in (tmp / "packet-edited").rglob("*") if p.is_file()))
        study.plan_path.write_bytes(plan_as_locked)
        # a test receipt overwritten after the opening is left out too
        ka = study.d / "receipts" / "known-answers.json"
        kept = ka.read_bytes()
        ka.write_bytes(kept + b" ")
        swapped = build_packet(FACTORY, "plan-is-clear", Run("study", study.d), tmp / "packet-swapped")
        ok("a test receipt overwritten after the opening is left out",
           not any(m["file"].endswith("known-answers.json") for m in swapped["material"]))
        ka.write_bytes(kept)
        # transcripts
        tdir = tmp / "record" / "analysis"
        tdir.mkdir(parents=True)
        for n, when in (("01", "2000-01-01T00:00:00Z"), ("02", "2999-01-01T00:00:00Z")):
            (tdir / f"{n}.answer.md").write_text("what the agent said " + ("SECRET-OUTCOME" if n == "02" else "before") + "\n")
            (tdir / f"{n}.run.json").write_text(json.dumps({"finished": when}))
        (tdir / "03.answer.md").write_text("no run record\n")
        logj.write_text(logj.read_text().replace("reads: [pre-lock-log, review-before-opening]", "reads: [plan, transcript-before-opening]"))
        tp = build_packet(leaky, "plan-is-clear", after, tmp / "packet-transcripts", transcripts=[tdir / "01.answer.md", tdir / "02.answer.md", tdir / "03.answer.md"])
        ok("a transcript enters only when its run record says it finished before the first opening; a later one, and one with no record, are left out",
           [m["file"] for m in tp["material"] if m["kind"] == "transcript-before-opening"] == ["material/transcript-before-opening/01.answer.md"]
           and len([x for x in tp["left_out"] if x["what"].startswith("transcript")]) == 2
           and any("declared and not proven" in m["held_by"] for m in tp["material"]))
        ok("a scorer that does not read transcripts is given none", any("does not read transcripts" in x["why"] for x in build_packet(
            FACTORY, "plan-is-clear", after, tmp / "packet-no-transcripts", transcripts=[tdir / "01.answer.md"])["left_out"]))
        ok("a packet is not written inside the study, nor into a folder that holds something",
           "outside the study" in refuses(build_packet, FACTORY, "plan-is-clear", after, study.d / "packet")
           and "is not empty" in refuses(build_packet, FACTORY, "plan-is-clear", after, tmp / "packet-late"))
        ok("a judge for explorations is not given a study", "is a study" in refuses(build_packet, FACTORY, "review-finds-holes", after, tmp / "packet-wrong"))

        # ---- sampling
        s = judge_of(FACTORY, "plan-is-clear")
        d1, d2 = sample(s, before), sample(s, after)
        ok("sampling is fixed by the scorer, the run and the first line of the log: it is the same before and after the opening",
           d1["draw"] == d2["draw"] and d1["sampled"] and 0 <= d1["draw"] < 100)
        never = dict(s, samplingRate=0)
        ok("a rate of 0 samples nothing and a rate of 100 everything", not sample(never, after)["sampled"] and sample(dict(s, samplingRate=100), after)["sampled"])
        share = sum(sample(dict(s, samplingRate=25, name=f"j{i}"), after)["sampled"] for i in range(400)) / 400
        ok("a rate of 25 samples about a quarter of the runs", 0.17 < share < 0.33)
        rare = leaky / "scorers" / "plan-is-clear" / "scorer.md"
        rare.write_text(rare.read_text().replace("samplingRate: 100", "samplingRate: 0"))
        ok("a run that is not sampled gets no packet unless a person asks for one, and the packet then says it was on demand",
           "is not one of the runs" in refuses(build_packet, leaky, "plan-is-clear", after, tmp / "packet-unsampled")
           and build_packet(leaky, "plan-is-clear", after, tmp / "packet-on-demand", on_demand=True)["sampling"]["on_demand"] is True)

        # ---- the verdict, read back
        v = tmp / "verdict.yaml"
        v.write_text("label: loose-ends\nreasoning: The decision rules name their fields; the screen is described in words that allow two readings.\n")
        got = record_verdict(tmp / "packet-late", v, "agent:judge-1", "claude-opus-5-5", tmp / "scores" / "judgements.jsonl")
        ok("a verdict is recorded with its label, its score, whether it passed, and the model that judged",
           got["label"] == "loose-ends" and got["score"] == 0.5 and got["passed"] is False and got["model"] == "claude-opus-5-5"
           and got["judged_by"] == "agent:judge-1" and json.loads((tmp / "scores" / "judgements.jsonl").read_text())["label"] == "loose-ends"
           and got["may_feed_improvement"] is True and "not proven" in got["model_is"])
        ok("a verdict by an agent with no model is refused", "names the model that judged" in refuses(record_verdict, tmp / "packet-late", v, "agent:judge-1", None, tmp / "x.jsonl"))
        ok("a verdict by another model than the scorer declares is refused",
           "is not this scorer's" in refuses(record_verdict, tmp / "packet-late", v, "agent:judge-1", "claude-sonnet-5-5", tmp / "x.jsonl"))
        person = record_verdict(tmp / "packet-late", v, "human:throwaway-placeholder", None, tmp / "scores" / "by-hand.jsonl")
        ok("a person may judge a packet by hand, and it is recorded as a person's", person["model"] is None and person["model_is"] == "a person judged")
        v2 = tmp / "verdict-2.yaml"
        v2.write_text("label: excellent\nreasoning: It reads very well indeed, top to bottom.\n")
        ok("a label that is not one of the scorer's is refused", "is not one of this scorer's labels" in refuses(record_verdict, tmp / "packet-late", v2, "human:throwaway-placeholder", None, tmp / "x.jsonl"))
        v2.write_text("label: one-reading\n")
        ok("a verdict with no reasoning is refused", "gives its reasoning" in refuses(record_verdict, tmp / "packet-late", v2, "human:throwaway-placeholder", None, tmp / "x.jsonl"))
        v2.write_text("label: one-reading\nreasoning: fine fine fine fine fine\nscore: 1\n")
        ok("a verdict file with a key of its own is refused", "two keys" in refuses(record_verdict, tmp / "packet-late", v2, "human:throwaway-placeholder", None, tmp / "x.jsonl"))
        shutil.copytree(tmp / "packet-late", tmp / "packet-tampered")
        shutil.copyfile(finding, tmp / "packet-tampered" / "material" / "plan" / "finding.md")
        ok("a packet that had a file added after it was made takes no verdict", "material it does not list" in refuses(record_verdict, tmp / "packet-tampered", v, "human:throwaway-placeholder", None, tmp / "x.jsonl"))
        (tmp / "packet-tampered" / "material" / "plan" / "finding.md").unlink()
        (tmp / "packet-tampered" / "material" / "plan" / "analysis-plan.yaml").write_text("changed\n")
        ok("a packet whose material was changed after it was made takes no verdict", "was changed after it was made" in refuses(record_verdict, tmp / "packet-tampered", v, "human:throwaway-placeholder", None, tmp / "x.jsonl"))
        default = record_verdict(tmp / "packet-early", v, "human:throwaway-placeholder", None)
        ok("by default a verdict is kept beside the packet, never in it nor in the run, and the study's log still checks out",
           (tmp / "judgements.jsonl").is_file() and default["run"] == "STUDY-J" and not (study.d / "judgements.jsonl").exists()
           and sorted(x.name for x in (tmp / "packet-early").iterdir()) == ["JUDGE.md", "material", "packet.json"]
           and study.chain_problems() == [] and sf.check_log(study, sf._posted(study))["status"] == sf.READY)
        ok("the record cannot be put inside the packet", "never in it" in refuses(record_verdict, tmp / "packet-early", v, "human:throwaway-placeholder", None,
                                                                                tmp / "packet-early" / "judgements.jsonl"))
        asked_for = (tmp / "packet-early" / "JUDGE.md").read_text()
        (tmp / "packet-early" / "verdict.yaml").write_text(v.read_text())
        first = record_verdict(tmp / "packet-early", None, "human:throwaway-placeholder", None)
        (tmp / "packet-early" / "verdict.yaml").write_text(v.read_text().replace("loose-ends", "two-analyses"))
        second = record_verdict(tmp / "packet-early", None, "human:throwaway-placeholder", None)
        kept = [json.loads(ln)["label"] for ln in (tmp / "judgements.jsonl").read_text().splitlines()]
        ok("JUDGE.md asks for the file `record` reads by default, and each run's verdict leaves the packet once recorded, so a second "
           "judge neither overwrites the first nor reads it",
           "`verdict.yaml`" in asked_for and "`scorers.py record --packet <this folder>` reads" in asked_for
           and first["label"] == "loose-ends" and second["label"] == "two-analyses" and kept[-2:] == ["loose-ends", "two-analyses"]
           and not (tmp / "packet-early" / "verdict.yaml").exists() and (tmp / "packet-early.verdict-1.yaml").is_file() and (tmp / "packet-early.verdict-2.yaml").is_file())
        (tmp / "packet-early" / "notes.txt").write_text("a file the packet was not made with\n")
        ok("a packet folder that holds a file it was not made with takes no verdict",
           "files it was not made with" in refuses(record_verdict, tmp / "packet-early", v, "human:throwaway-placeholder", None))
        (tmp / "packet-early" / "notes.txt").unlink()

        # ---- the Claude Code path, against a stand-in for the program
        fake = tmp / "fake-claude"
        fake.write_text("#!/bin/sh\ncat > \"$PWD.seen-input.txt\"\necho \"$@\" > \"$PWD.seen-args.txt\"\n"
                        "echo '{\"result\": \"Here is my answer. {\\\"label\\\": \\\"one-reading\\\", \\\"reasoning\\\": \\\"Every rule names its field, comparison and value.\\\"}\", "
                        "\"modelUsage\": {\"claude-test-1\": {}}, \"is_error\": false}'\n")
        fake.chmod(0o755)
        shutil.copytree(tmp / "packet-late", tmp / "packet-claude", ignore=shutil.ignore_patterns("judgement.json"))
        cj = judge_with_claude(tmp / "packet-claude", str(fake), tmp / "scores" / "claude.jsonl")
        seen = (tmp / "packet-claude.seen-input.txt").read_text()
        ok("the Claude Code path hands the judge the rubric and the packet's files and nothing else, asks for the declared model, and records the answer",
           cj["label"] == "one-reading" and cj["passed"] is True and "--model claude-opus-5-5" in (tmp / "packet-claude.seen-args.txt").read_text()
           and "## The rubric" in seen and "SECRET-OUTCOME" not in seen and "opening.started" not in seen
           and cj["models_the_platform_reported"] == ["claude-test-1"] and cj["judged_by"] == "agent:judge-plan-is-clear")
        fake.write_text("#!/bin/sh\ncat > /dev/null\necho 'I would rather not say.'\n")
        shutil.copytree(tmp / "packet-late", tmp / "packet-claude-2", ignore=shutil.ignore_patterns("judgement.json"))
        ok("an answer that cannot be read records nothing", "did not answer in a form that can be read" in refuses(judge_with_claude, tmp / "packet-claude-2", str(fake), tmp / "scores" / "none.jsonl")
           and not (tmp / "scores" / "none.jsonl").exists())

        # ---- an exploration: its log up to the hand-over, its lead and the review of it
        x = sf.Study(tmp / "explorations" / "EXPLORATION-J")
        x.log = x.d / "exploration-log.jsonl"
        x.d.mkdir(parents=True)
        (x.d / "request.md").write_text("# Request\n\nWhat is there?\n")
        (x.d / "lead.md").write_text("# A lead\n\nThree looks were run and one choice was made after them.\n\n**How many things were tried.** 3 looks were run "
                                     "and logged, 0 of them failed, and 0 more were refused at the fence. The count is taken from the exploration log, not from memory.\n")
        (x.d / "verdicts").mkdir()
        (x.d / "verdicts" / "REVIEW-001.md").write_text("# Review\n\nLOOK-002 reproduces (receipts/LOOK-002.json).\n")
        sha_of = lambda p: sha((x.d / p).read_bytes())  # noqa: E731
        x.append("human:tester", "exploration.started", {"id": "EXPLORATION-J", "request": {"file": "request.md", "sha": sha_of("request.md")}})
        x.append("human:tester", "look.run", {"id": "LOOK-001"})
        x.append("human:tester", "lead.recorded", {"md_sha": sha_of("lead.md"), "version": 1})
        x.append("human:reviewer", "review.verdict", {"file": "verdicts/REVIEW-001.md", "sha": sha_of("verdicts/REVIEW-001.md"), "verdict": "no-holes-found"})
        x.append("human:tester", "choice.recorded", {"choice": "which file", "paths": [str(x.d / "looks" / "tail.py"), str(tmp / "elsewhere" / "monthly.csv"),
                                                                                  "/home/someone/data/monthly.csv"]})
        x.append("human:tester", "exploration.ended", {"outcome": "lead"})
        x.append("human:coordinator", "handed.over", {"study_id": "STUDY-X"})
        x.append("human:curator", "note.resolved", {"id": "NOTE-001", "comment": "SECRET-OUTCOME: the study that followed refuted this"})
        xr = Run("exploration", x.d)
        xp = build_packet(FACTORY, "review-finds-holes", xr, tmp / "packet-exploration")
        xtext = b"".join(p.read_bytes() for p in (tmp / "packet-exploration").rglob("*") if p.is_file())
        ok("an exploration's packet holds its log up to the hand-over, its lead and the review of it, and nothing written after the hand-over",
           {m["kind"] for m in xp["material"]} == {"exploration-log", "lead", "review-before-opening"} and b"SECRET-OUTCOME" not in xtext
           and b"handed.over" in xtext and any("after the hand-over" in q["why"] for q in xp["left_out"]))
        ok("A4-12: the log in a packet names no path outside the packet: the run's folder and every other path of the machine are replaced, "
           "and the packet says how many and keeps the checksum as recorded",
           str(tmp).encode() not in xtext and b"/home/someone" not in xtext and b"<the run>/looks/tail.py" in xtext and b"<a place outside the packet>" in xtext
           and any(m.get("paths_replaced", 0) >= 3 and m.get("sha256_as_recorded") for m in xp["material"] if m["kind"] == "exploration-log"))
        cp = build_packet(FACTORY, "exploration-owns-its-count", xr, tmp / "packet-count")
        counted = (tmp / "packet-count" / "material" / "lead" / "lead.md").read_text()
        ok("the count judge is given the lead with the tool's own count lines left in, and its rubric says its task is the prose against them",
           "**How many things were tried.** 3 looks were run" in counted and {m["kind"] for m in cp["material"]} == {"exploration-log", "lead"}
           and "check the author's own prose against them" in judge_of(FACTORY, "exploration-owns-its-count")["rubric"])
        (x.d / "lead.md").write_text("# A lead\n\nRewritten after the study: SECRET-OUTCOME.\n")
        xp2 = build_packet(FACTORY, "exploration-owns-its-count", Run("exploration", x.d), tmp / "packet-exploration-2")
        ok("a lead rewritten after it was recorded is left out", "lead" not in {m["kind"] for m in xp2["material"]}
           and b"SECRET-OUTCOME" not in b"".join(p.read_bytes() for p in (tmp / "packet-exploration-2").rglob("*") if p.is_file()))
        ok("a judge for studies is not given an exploration", "is an exploration" in refuses(build_packet, FACTORY, "plan-is-clear", xr, tmp / "packet-wrong-2"))
        ok("a folder that is neither a study nor an exploration is refused, and so is a log that does not check out",
           "holds no study-log.jsonl" in refuses(Run, "study", tmp) and (x.log.write_text(x.log.read_text().replace("LOOK-001", "LOOK-009")) or True)
           and "does not check out" in refuses(Run, "exploration", x.d))
        ok("the self-test leaves no bytecode folder beside the tools", not (HERE / "__pycache__").exists())
    finally:
        sf.Study.default_model = None
        sys.stdout = stdout
        quiet.close()
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1
