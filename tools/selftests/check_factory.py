# The self-test of tools/check_factory.py, moved out of it unchanged. Not a tool and not a module of its own: `check_factory.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in check_factory.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- the self-test
SO_LINE = "    route: told-the-agent                      # told-the-agent (the default); pull-request, on the platform above as the lock; or practice"


def selftest() -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="check-factory-")).resolve()
    try:
        def copy(name: str) -> Path:
            d = tmp / name
            shutil.copytree(REPO / "factory", d / "factory", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(REPO / "tools", d / "tools", ignore=shutil.ignore_patterns("__pycache__"))
            for plan in (REPO / "examples").glob("*/system-trial/analysis-plan.yaml"):
                (d / plan.parent.relative_to(REPO)).mkdir(parents=True)
                shutil.copyfile(plan, d / plan.relative_to(REPO))
            return d / "factory"

        def edit(d: Path, rel: str, old: str, new: str, times: int = 1) -> None:
            f = d / rel
            text = f.read_text()
            assert text.count(old) >= times, (rel, old)
            f.write_text(text.replace(old, new, times))

        def write(d: Path, rel: str, text: str) -> None:
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text)

        def recorded_change(d: Path, version: str = "99.0.0-selftest") -> None:
            """What a person does when they change the acts by people: a new version, and a record of the change log naming them."""
            text = (d / "factory.yaml").read_text()
            (d / "factory.yaml").write_text(re.sub(r"(?m)^version: (\S+)", f"version: {version}", text, count=1))
            spec = load_yaml((d / "factory.yaml").read_text())
            with (d / "change-log.jsonl").open("a") as f:
                f.write(json.dumps({"problem_class": "a selftest", "change": "the acts by people changed", "predicted": "as said",
                                    "context": {"definition_version": version, "acts_sha256": acts_sha256(spec)}}) + "\n")

        def case(name: str, change, expect: str, word: str = "invalid") -> None:
            d = copy(f"case-{len(results)}")
            change(d)
            got = result(d)
            results.append((name, got[0] == word and any(expect in q for q in got[2] + got[3])))

        own = result(copy("clean"))
        results.append(("this repository's own definition is valid", own[0] == "valid" and own[1] == 0))
        # the three results
        results.append(("a folder with no factory.yaml is not validated, which is not a pass",
                        result(tmp)[0:2] == ("not validated", 2) and result(tmp / "nowhere")[0:2] == ("not validated", 2)))
        case("a schema version this tool does not know is not validated", lambda d: edit(d, "factory.yaml", "science-factory/v1alpha1", "science-factory/v9"),
             "is not one this tool knows", "not validated")
        case("a definition with no schema version is invalid", lambda d: edit(d, "factory.yaml", "schemaVersion: science-factory/v1alpha1", "schemaTag: x"),
             "carries no `schemaVersion`")
        case("a file that cannot be read as text is not validated", lambda d: (d / "runners/local.yaml").write_bytes(b"\xff\xfe\x00bad"),
             "cannot be read", "not validated")
        case("a git ref a benchmark names that cannot be looked up is not validated",
             lambda d: edit(d, "benchmarks/built-in-gain/suite.yaml", 'definition: {path: "."}', 'definition: {ref: "no-such-ref-anywhere"}'),
             "names the git ref", "not validated")
        # form
        case("an unknown key in factory.yaml is refused", lambda d: edit(d, "factory.yaml", "alias: built-in-example", "alias: built-in-example\nnickname: x"),
             "the key `nickname` is not one this schema has")
        case("a key given twice is refused", lambda d: edit(d, "factory.yaml", "alias: built-in-example", "alias: built-in-example\nalias: another"),
             "given twice")
        case("an unknown key in an agent file is refused", lambda d: edit(d, "agents/review/agent.md", "runner: local", "runner: local\nsecrets: [X]"),
             "the key `secrets` is not one this schema has")
        case("a required key that is missing is reported", lambda d: edit(d, "runners/local.yaml", "\nstatus: built", "\nstate: built"), "the key `status` is required")
        case("a file at a place the tree has none for is refused", lambda d: write(d, "agents/notes.txt", "x"), "at no place the definition tree has")
        case("a name inside a file is refused: the path is the name", lambda d: edit(d, "agents/review/agent.md", "runner: local", "runner: local\nname: reviewer"),
             "the name of this resource is its path")
        case("a folder whose name is not a name is refused", lambda d: (d / "scorers/chain-of-custody").rename(d / "scorers/Chain_Of_Custody"),
             "is not a name")
        case("a symlink in the tree is refused", lambda d: (d / "runners/other.yaml").symlink_to(d / "runners/local.yaml"), "is a symlink")
        case("a stage given twice is refused", lambda d: edit(d, "factory.yaml", "    - id: plan\n", "    - id: ask\n"), "the stage `ask` is given twice")
        # references
        case("an agent whose harness is not a folder", lambda d: edit(d, "agents/review/agent.md", "harness: claude-code", "harness: codex"),
             "the harness `codex` is not a folder in harnesses/")
        case("an agent whose model the harness does not list", lambda d: edit(d, "agents/review/agent.md", "model: claude-opus-5-5", "model: gpt-unlisted"),
             "is not one the harness `claude-code` lists")
        case("an agent whose model is a router", lambda d: edit(d, "agents/analysis/agent.md", "model: claude-sonnet-5-5", "model: auto"),
             "a router or a stand-in, not a concrete model")
        case("an agent whose runner is not a file", lambda d: edit(d, "agents/curating/agent.md", "runner: local", "runner: cluster"),
             "the runner `cluster` is not a file in runners/")
        case("the default model is not one the default harness lists", lambda d: edit(d, "factory.yaml", "  model: claude-sonnet-5-5 ", "  model: some-other-model "),
             "factory.yaml, agentDefaults: the model")
        case("a coordinator that is not an agent", lambda d: edit(d, "factory.yaml", "coordinator: coordinating", "coordinator: foreman"),
             "the coordinator `foreman` is not an agent")
        case("a stage done by something that is not an agent", lambda d: edit(d, "factory.yaml", "      done_by: [curating]", "      done_by: [librarian]"),
             "is done by `librarian`, which is not an agent")
        case("a stage finished by a check the tool does not have", lambda d: edit(d, "factory.yaml", "done_when: [plan-complete]", "done_when: [looks-fine]"),
             "which the study tool cannot check")
        case("a deterministic scorer naming a check the tool does not have",
             lambda d: edit(d, "scorers/notes-curated/scorer.md", "check: notes-on-curation-list", "check: notes-look-tidy"), "is not one the study tool evaluates")
        case("a judge that scores an agent that does not exist",
             lambda d: edit(d, "scorers/plan-is-clear/scorer.md", "agents: [analysis]", "agents: [planner]"), "which is not an agent")
        case("a judge whose model is not concrete", lambda d: edit(d, "scorers/plan-is-clear/scorer.md", "model: claude-opus-5-5", "model: auto"),
             "a router or a stand-in")
        case("a benchmark configuration that points at no definition",
             lambda d: edit(d, "benchmarks/built-in-gain/suite.yaml", 'definition: {path: "."}', 'definition: {path: "../elsewhere"}'), "no factory.yaml is there")
        case("a benchmark that lists a case with no file",
             lambda d: (d / "benchmarks/built-in-gain/cases/no-gain.yaml").unlink(), "cases/no-gain.yaml does not exist")
        case("a case file the suite does not list",
             lambda d: shutil.copyfile(d / "benchmarks/built-in-gain/cases/no-gain.yaml", d / "benchmarks/built-in-gain/cases/stray.yaml"),
             "is a case the suite does not list")
        case("a comparison that names a configuration the suite does not have",
             lambda d: edit(d, "benchmarks/built-in-gain/suite.yaml", "candidate: same-again", "candidate: the-new-one"), "is not one of its configurations")
        case("a benchmark whose plan is not there",
             lambda d: edit(d, "benchmarks/built-in-gain/suite.yaml", "plan: examples/stand-alone/system-trial", "plan: examples/nowhere"), "no analysis-plan.yaml is there")
        case("a runner whose contract has other keys than the twelve", lambda d: edit(d, "runners/local.yaml", "  cancel:", "  stop:"),
             "does not have exactly the keys")
        case("A5-01: the definition pins the scripts' interpreter by a path, not a version",
             lambda d: edit(d, "factory.yaml", '  python: "3.13"', '  python: "/tmp/planted/python3"'), "scripts.python is `/tmp/planted/python3`")
        case("A5-01: the definition pins the scripts' interpreter by a program's name", lambda d: edit(d, "factory.yaml", '  python: "3.13"', '  python: "pypy"'),
             "scripts.python is `pypy`")
        case("A5-05: the definition names a package index that is not an https address",
             lambda d: edit(d, "factory.yaml", "  package_index: https://pypi.org/simple", "  package_index: http://127.0.0.1:9/simple"),
             "scripts.package_index is `http://127.0.0.1:9/simple`")
        case("A5-05: a key under scripts the tool does not know", lambda d: edit(d, "factory.yaml", "  package_index: https://pypi.org/simple",
             "  package_index: https://pypi.org/simple\n  find_links: /tmp/wheels"), "find_links")
        case("where_it_runs names a runner that is not a file", lambda d: edit(d, "factory.yaml", "  tests: local", "  tests: laptop"),
             "where_it_runs.tests names `laptop`")
        case("a checker that is not pinned by a checksum", lambda d: edit(d, "checkers.yaml", "sha256: cc11ab5f", "sha256: latest-cc11ab5f"),
             "is not pinned by a sha256")

        def unpinned(d: Path) -> None:
            write(d.parent, "tools/a_checker.py", "print('ok')\n")
            edit(d, "checkers.yaml", "checkers:\n", "checkers:\n  - {name: a_checker.py, what: a local checker, path: tools/a_checker.py, sha256: \"" + "0" * 64 + "\"}\n")
        case("a pinned checker whose file is not the bytes that are pinned", unpinned, "is not the bytes that are pinned")
        # roles (check_roles.py, called)
        case("the role check's rules are part of the result: an agent may not call the lock",
             lambda d: edit(d, "agents/coordinating/agent.md", '  - "tools/sf.py close"', '  - "tools/sf.py close"\n  - "tools/sf.py lock"'), "roles:")
        case("an agent file and a skill that give different orders",
             lambda d: edit(d, "agents/review/skills/review-work/SKILL.md", "Your account for the coordinating agent goes in `record/review/`", "Your account goes beside the author's"),
             "do not say the same thing")
        nv = copy("no-tools")
        shutil.rmtree(nv.parent / "tools")
        results.append(("without the tools the agents' commands cannot be looked up: not validated", result(nv)[0] == "not validated"))
        # acts
        case("an act by people that is not a stage people do", lambda d: edit(d, "factory.yaml", "      done_by: people\n      done_when: [steward-decided]", "      done_by: [curating]\n      done_when: [steward-decided]"),
             "acts:")
        case("an agent may call the signature, named as an act", lambda d: edit(d, "agents/curating/agent.md", '  - "tools/sf.py resolve"', '  - "tools/sf.py resolve"\n  - "tools/sf.py signature"'),
             "acts: agents/curating/agent.md")
        case("an act that is a pull request and names a harness that is not a folder",
             lambda d: edit(d, "factory.yaml", "    harness: github                          # a folder", "    harness: gitlab                          # not a folder"),
             "the platform's `harness` (gitlab) is not a folder in harnesses/")
        case("an act that is a pull request and asks for no approval by anybody",
             lambda d: edit(d, "factory.yaml", "    approvals: 1                             # approving reviews by people other than the pull request's author", "    approvals: 0"),
             "`approvals` is not a whole number of at least 1")
        case("an act that is a pull request and names no protected branch",
             lambda d: edit(d, "factory.yaml", "    protected_branch: main                   # the merge that is the act lands here", '    protected_branch: ""'),
             "names no `protected_branch`")
        # row 1.20: the platform the acts share, lacking any one of its five fields, refuses the definition, naming the field
        platform_lines = [ln for ln in (tmp / "clean" / "factory" / "factory.yaml").read_text().split("\n  platform:\n", 1)[1].split("\n")[:5]]
        lacking = {}
        for ln in platform_lines:
            d_ = copy(f"platform-lacking-{ln.split(':')[0].strip()}")
            edit(d_, "factory.yaml", ln + "\n", "")
            lacking[ln.split(":")[0].strip()] = result(d_)
        words = {"harness": "the platform's `harness` (None) is not a folder", "repository": "the platform's `repository` does not name",
                 "protected_branch": "names no `protected_branch`", "merge_methods": "the platform's `merge_methods` is empty",
                 "approvals": "the platform's `approvals` is not a whole number"}
        no_block = copy("no-platform")
        edit(no_block, "factory.yaml", "\n  platform:\n" + "\n".join(platform_lines) + "\n", "\n")
        results.append(("row 1.20: acts that are pull requests on a platform lacking its harness, its repository, its protected branch, its "
                        "merge methods or its approvals, one at a time, or with no platform at all, are refused, each naming what is missing",
                        sorted(lacking) == sorted(words) and all(got[0] == "invalid" and any(words[k] in q for q in got[2]) for k, got in lacking.items())
                        and (lambda got: got[0] == "invalid" and any("has no `procedure.platform`" in q for q in got[2]))(result(no_block))))
        case("an act or the so what that names a field of the platform itself, so that one could name another repository, is refused",
             lambda d: (edit(d, "factory.yaml", "      route: pull-request                      # how a real study makes this act",
                             "      repository: example-org/another-place\n      route: pull-request                      # how a real study makes this act"),
                        edit(d, "factory.yaml", SO_LINE, "    harness: github\n" + SO_LINE.replace("told-the-agent ", "pull-request   ", 1))),
             "the key `repository` is not one this schema has")
        case("an act with a route this tool does not know",
             lambda d: edit(d, "factory.yaml", "      route: pull-request                      # how a real study makes this act", "      route: by-word-of-mouth      #"),
             "route")
        case("one act a pull request and the other practice",
             lambda d: edit(d, "factory.yaml", "      route: pull-request\n      shows: [the question, what the opening showed",
                            "      route: practice\n      shows: [the question, what the opening showed"),
             "one act is a pull request and the other is practice")
        def practice_acts(d: Path) -> None:
            """Both acts declared as practice, with nothing about the opening of a lock on the platform."""
            edit(d, "factory.yaml", "      route: pull-request                      # how a real study makes this act, on the platform above; "
                 "`--local-practice` is the named exception\n", "      route: practice\n")
            edit(d, "factory.yaml", "      route: pull-request\n      shows: [the question, what the opening showed",
                 "      route: practice\n      shows: [the question, what the opening showed")
            text = (d / "factory.yaml").read_text()
            (d / "factory.yaml").write_text("".join(ln for ln in text.splitlines(keepends=True)
                                                    if not ln.startswith(("      opening_needs: ", "      opening_without_verification: "))))
        case("an act declared as practice that still names a branch and approvals",
             lambda d: practice_acts(d), "declared as practice (typed at a command line) and the platform still names a branch")
        clean = tmp / "clean" / "factory"
        practice = copy("practice-factory")
        practice_acts(practice)
        edit(practice, "factory.yaml", "\n  platform:\n" + "\n".join(platform_lines) + "\n", "\n")  # practice acts, and a so what told to the agent, ask no platform
        unrecorded = result(practice)
        recorded_change(practice)
        results.append(("a factory whose two acts are both declared as practice is valid once the change is recorded under a new version, and "
                        "the summary of that change says what practice means",
                        unrecorded[0] == "invalid" and any("is not the block any record of the change log names" in q for q in unrecorded[2])
                        and result(practice)[0] == "valid" and "A practice act is typed at a command line and proves nothing about who acted"
                        in "\n".join(summary(clean, practice))))
        case("an act that is a pull request and names no repository on the platform",
             lambda d: edit(d, "factory.yaml", "    repository: example-org/example-studies", "    repository: somewhere"),
             "`repository` does not name the repository on the platform")
        case("an overclaiming check that names no list of phrases",
             lambda d: edit(d, "scorers/overclaiming-in-findings/scorer.md", "phrases: overclaiming-in-leads/phrases.yaml\n", ""), "names its list of phrases")
        case("a list of phrases with a pattern that does not compile",
             lambda d: edit(d, "scorers/overclaiming-in-leads/phrases.yaml", '{pattern: "clearly",', '{pattern: "clearly(",'), "not a pattern that compiles")
        case("a list of phrases with a key of its own",
             lambda d: edit(d, "scorers/overclaiming-in-leads/phrases.yaml", 'why: "if it is clear', 'severity: high, why: "if it is clear'), "the key `severity` is not one")
        case("the overclaiming check of findings marked as feeding a proposal",
             lambda d: edit(d, "scorers/overclaiming-in-findings/scorer.md", "selfImprovement: false", "selfImprovement: true"), "`selfImprovement: true` on a scorer that reads finding")
        def promoted(d: Path, recorded: bool = True) -> None:
            """A method promoted from a look, made by hand in the shape `explore.py promote` writes, beside the definition."""
            m = d.parent / "methods" / "rows-counted"
            (m / "known-answers" / "LOOK-001" / "inputs").mkdir(parents=True)
            (m / "rows.py").write_text("import json, sys\nprint('rows', len(json.load(open(sys.argv[1]))['rows']))\n")
            (m / "known_answer_tests.py").write_text("print('the cases of rows-counted')\n")
            (m / "README.md").write_text("# rows-counted\n\n**What it computes.** The number of rows in a record, as one line.\n\n"
                                         "**On what inputs.** One JSON file with a list under `rows`.\n\n**Known limits.** It reads nothing else and checks no row.\n")
            case_dir = m / "known-answers" / "LOOK-001"
            (case_dir / "case.json").write_text('{"look": "LOOK-001", "args": ["d.json"], "inputs": ["d.json"]}\n')
            (case_dir / "expected.out.txt").write_text("rows 2\n")
            (case_dir / "inputs" / "d.json").write_text('{"rows": [1, 2]}\n')
            files = {q.relative_to(case_dir).as_posix(): sha_of(q) for q in sorted(case_dir.rglob("*")) if q.is_file()}
            (m / "method.json").write_text(json.dumps({"promoted": True, "name": "rows-counted", "from": {"exploration": "E-1", "look": "LOOK-001"},
                                                       "script": {"file": "rows.py", "sha256": sha_of(m / "rows.py")},
                                                       "tests": {"file": "known_answer_tests.py", "sha256": sha_of(m / "known_answer_tests.py")},
                                                       "readme": {"file": "README.md", "sha256": sha_of(m / "README.md")}, "cases": {"LOOK-001": files}}))
            if recorded:
                with (d / "change-log.jsonl").open("a") as f:
                    f.write(json.dumps({"change": "Promote methods/rows-counted from E-1", "predicted": "its cases reproduce"}) + "\n")
        good_method = copy("method-good")
        promoted(good_method)
        results.append(("a method promoted from a look, whole and recorded in the change log with a prediction, is valid", result(good_method)[0] == "valid"))
        case("a promoted method that no record of the change log names", lambda d: promoted(d, recorded=False), "no record of the change log names")
        case("a promoted method whose script was changed after the promotion",
             lambda d: (promoted(d), (d.parent / "methods" / "rows-counted" / "rows.py").write_text("print('rows', 3)\n")), "the script `rows.py` is missing or is not the file")
        case("a promoted method whose known-answer case was changed",
             lambda d: (promoted(d), (d.parent / "methods" / "rows-counted" / "known-answers" / "LOOK-001" / "expected.out.txt").write_text("rows 3\n")),
             "the case LOOK-001's file")
        case("a promoted method whose README does not say its known limits",
             lambda d: (promoted(d), (d.parent / "methods" / "rows-counted" / "README.md").write_text("# rows-counted\n")), "the README `README.md` is missing or is not the file")
        case("a definition with no so what for a reviewed lead",
             lambda d: write(d, "factory.yaml", "\n".join(ln for ln in (d / "factory.yaml").read_text().split("\n  so_what:\n")[0].split("\n"))
                            + "\n  rules_for_people:" + (d / "factory.yaml").read_text().split("\n  rules_for_people:", 1)[1]), "`procedure.so_what` is missing")
        case("an agent that may call the so what, a person's answer",
             lambda d: edit(d, "agents/coordinating/agent.md", '  - "tools/explore.py status"', '  - "tools/explore.py status"\n  - "tools/explore.py so-what"'),
             "the so what: a person's answer")
        case("a so what with an answer the exploring tool does not take",
             lambda d: edit(d, "factory.yaml", "answers: [worth-confirming, try-instead, not-interesting, needs-an-expert]", "answers: [worth-confirming, maybe]"),
             "`so_what.answers`")
        case("tiers: a lock told to the agent is refused: what opens fresh data or signs a finding is a verified approval, never a person's "
             "word to an agent", lambda d: edit(d, "factory.yaml", "      route: pull-request                      # how a real study makes this act",
                                                "      route: told-the-agent                    # how a real study makes this act"),
             "is a person's approval of a pull request, verified with the platform, and never the person's word to an agent")
        case("tiers: so is a signature told to the agent",
             lambda d: edit(d, "factory.yaml", "      route: pull-request\n      shows: [the question, what the opening showed",
                            "      route: told-the-agent\n      shows: [the question, what the opening showed"), "the signature is declared `told-the-agent`")
        case("a so what declared as practice, under acts declared as practice, that still names a platform",
             lambda d: (practice_acts(d), edit(d, "factory.yaml", SO_LINE, SO_LINE.replace("told-the-agent ", "practice       ", 1))),
             "declared as practice (typed) and `procedure.platform` still names")
        case("a so what as a pull request under acts declared as practice",
             lambda d: (practice_acts(d), edit(d, "factory.yaml", SO_LINE, SO_LINE.replace("told-the-agent ", "pull-request   ", 1))),
             "the so what is a pull request and the acts are declared as practice")
        case("local mode: acts made on this machine under a platform block that still names a repository and a branch are refused",
             lambda d: (edit(d, "factory.yaml", "      route: pull-request                      # how a real study makes this act",
                             "      route: local                             # how a real study makes this act"),
                        edit(d, "factory.yaml", "      route: pull-request\n      shows: [the question, what the opening showed",
                             "      route: local\n      shows: [the question, what the opening showed")),
             "local mode names no repository, branch, approvals or merge methods")
        case("a so what with a route the exploring tool no longer takes (a comment, before 0.41.0)",
             lambda d: edit(d, "factory.yaml", SO_LINE, SO_LINE.replace("told-the-agent ", "comment        ", 1)), "route")
        case("a knowledge acceptance with a route this tool does not know",
             lambda d: edit(d, "factory.yaml", "    route: told-the-agent                      # told-the-agent (the default); pull-request; or practice",
                            "    route: by-word-of-mouth"), "route")
        case("an act whose merge methods include a rebase merge, which the study tool does not accept",
             lambda d: edit(d, "factory.yaml", "    merge_methods: [merge]", "    merge_methods: [merge, rebase]"), "merge_methods")
        case("an act that is a pull request with no merge method at all",
             lambda d: edit(d, "factory.yaml", "    merge_methods: [merge]", "    merge_methods: []"), "`merge_methods` is empty")
        case("an opening that is declared to need less than a verified lock",
             lambda d: edit(d, "factory.yaml", "      opening_needs: verified", "      opening_needs: a merge found with git"), "opening_needs")
        case("an opening without verification that is neither refused nor allowed with a reason",
             lambda d: edit(d, "factory.yaml", "      opening_without_verification: refused", "      opening_without_verification: allowed"),
             "opening_without_verification")
        case("the signature claims to say whether held-out data may be opened without verification",
             lambda d: edit(d, "factory.yaml", "      route: pull-request\n      shows: [the question, what the opening showed",
                            "      route: pull-request\n      opening_without_verification: refused\n      shows: [the question, what the opening showed"),
             "which belongs to the lock")
        allows = copy("allows-an-unverified-opening")
        edit(allows, "factory.yaml", "      opening_without_verification: refused", "      opening_without_verification: allowed-with-a-reason")
        one_word = result(allows)
        recorded_change(allows, "99.0.0-the-acts-as-shipped")
        edit(allows, "factory.yaml", "      opening_without_verification: allowed-with-a-reason", "      opening_without_verification: refused")
        recorded_change(allows, "99.0.0-the-acts-as-shipped")
        edit(allows, "factory.yaml", "      opening_without_verification: refused", "      opening_without_verification: allowed-with-a-reason")
        results.append(("A4-11: the exception allowed by a one-word edit, with the version unchanged and no record in the change log, is invalid, "
                        "and says that a change to the acts by people is recorded under a new version",
                        one_word[0] == "invalid" and any("not the block any record of the change log names" in q and "new version" in q for q in one_word[2])))
        with (allows / "change-log.jsonl").open("a") as f:
            f.write(json.dumps({"problem_class": "x", "change": "allow it", "predicted": "x", "context": {
                "definition_version": load_yaml((allows / "factory.yaml").read_text())["version"],
                "acts_sha256": acts_sha256(load_yaml((allows / "factory.yaml").read_text()))}}) + "\n")
        same_version = result(allows)
        results.append(("A4-11: a record of the change made under the version the earlier acts were recorded under is not enough: a change to "
                        "the acts by people changes the version",
                        same_version[0] == "invalid" and any("a change to the acts by people changes the version" in q for q in same_version[2])))
        allows = copy("allows-an-unverified-opening-recorded")
        edit(allows, "factory.yaml", "      opening_without_verification: refused", "      opening_without_verification: allowed-with-a-reason")
        recorded_change(allows)
        results.append(("a definition that allows an opening on an unverified lock, under a new version with a record of the change, is valid, "
                        "and the summary of that change says so in words",
                        result(allows)[0] == "valid" and "From now on a person may open the held-out data on a lock nobody verified"
                        in "\n".join(summary(clean, allows))))
        # A4-02: bytecode is part of what the checksum binds, the validator refuses it, and the lock refuses what nothing binds
        planted = copy("bytecode-planted")
        before_sum, before_tools = tree_checksum(planted)["sha256"], tools_checksum(planted.parent / "tools")["sha256"]
        (planted / "harnesses/github/__pycache__").mkdir()
        (planted / "harnesses/github/__pycache__/verify_acts.cpython-313.pyc").write_bytes(b"\x00 ATTACK MARKER")
        (planted.parent / "tools/__pycache__").mkdir()
        (planted.parent / "tools/__pycache__/check_factory.cpython-313.pyc").write_bytes(b"\x00 ATTACK MARKER")
        (planted.parent / "tools/json.py").write_text("raise SystemExit('a module named like one the tools import')\n")
        got = result(planted)
        found = unbound_files(planted, planted.parent / "tools")
        results.append(("A4-02: bytecode beside the verifier changes the definition's checksum, and the definition is invalid: a definition is source",
                        tree_checksum(planted)["sha256"] != before_sum and got[0] == "invalid"
                        and any("harnesses/github/__pycache__/verify_acts.cpython-313.pyc is bytecode" in q for q in got[2])))
        results.append(("A4-02: bytecode and a stray file in tools/ change the tools' checksum, and both are listed as bound by nothing",
                        tools_checksum(planted.parent / "tools")["sha256"] != before_tools
                        and any(q.startswith("tools/__pycache__") for q in found) and any(q.startswith("tools/json.py") for q in found)
                        and any(q.startswith("factory/harnesses/github/__pycache__") for q in found)))
        results.append(("a clean copy of the definition and the tools holds nothing bound by nothing", unbound_files(clean, clean.parent / "tools") == []))
        case("a harness that carries the acts and does not say where its platform answers",
             lambda d: edit(d, "harnesses/github/harness.yaml", "  api: https://api.github.com", "  api: http://localhost:8080"),
             "names no `platform.api` that begins with https://")
        elsewhere = copy("another-repository")
        edit(elsewhere, "factory.yaml", "    repository: example-org/example-studies", "    repository: example-org/another-place")
        results.append(("the summary of a change to the repository the verification asks about says so, for each act",
                        "\n".join(summary(clean, elsewhere)).count("The verification asks the platform about another repository from now on") == 2))
        # A3-3: what the checksum binds beside the bytes
        was = tree_checksum(clean)["sha256"]
        moded = copy("a-mode-changed")
        target = moded / "scorers/chain-of-custody/scorer.md"
        target.chmod(0o777)
        results.append(("A3-3: a file of the definition made executable, its bytes unchanged, changes the tree's checksum, and the summary names the file",
                        tree_checksum(moded)["sha256"] != was and tree_checksum(copy("a-plain-copy"))["sha256"] == was
                        and "scorers/chain-of-custody/scorer.md" in "\n".join(summary(clean, moded))))
        linked = copy("a-link-swapped-in")
        same = linked / "runners/local.yaml"
        kept = linked.parent / "the-same-bytes.yaml"
        same.rename(kept)
        same.symlink_to(kept)
        results.append(("A3-3: a file swapped for a symlink to the same bytes changes the tree's checksum, is listed as a link, and the tree is invalid",
                        same.read_bytes() == (clean / "runners/local.yaml").read_bytes() and tree_checksum(linked)["sha256"] != was
                        and links_in(linked) == ["runners/local.yaml"] and result(linked)[0] == "invalid"))
        fewer = copy("fewer-approvals")
        edit(fewer, "factory.yaml", "    approvals: 1                             # approving reviews by people other than the pull request's author", "    approvals: 3")
        results.append(("the summary of a change to how many people must approve names the act, the key and both values, and says when fewer are asked",
                        "the lock: `approvals` was 1 and is 3" in "\n".join(summary(clean, fewer))
                        and "the lock: `approvals` was 3 and is 1. Fewer people now have to approve" in "\n".join(summary(fewer, clean))))
        results.append(("the harness that carries the acts is part of the definition: its workflow, its two scripts and its fixtures are under the checksum",
                        all(any(rel == f"harnesses/github/{name}" for rel in files_of(clean)) for name in
                            ("harness.yaml", "acts.workflow.yml", "verify_request.py", "record_act.py", "verify_acts.py", "README.md", "CODEOWNERS.template"))))
        # skills
        case("a skill defined twice", lambda d: shutil.copytree(d / "skills/read-what-is-known", d / "agents/review/skills/read-what-is-known"),
             "a skill's name is used once")
        case("a shared skill that one agent alone uses", lambda d: (d / "agents/review/skills/review-work").rename(d / "skills/review-work"),
             "belongs in that agent's own folder")
        case("a skill folder with no SKILL.md", lambda d: (d / "skills/read-what-is-known/SKILL.md").rename(d / "skills/read-what-is-known/skill.txt"),
             "has no SKILL.md")
        # MCP servers per agent
        tide = ("mcp_servers:\n  tide-api:\n    description: an outside server\n    command: [npx, -y, tide-mcp@1.2.3]\n"
                "    package: {name: tide-mcp, version: 1.2.3, registry: npm}\n    env: [TIDE_API_TOKEN]\n")
        def named_by_analysis(d: Path, block: str = tide) -> None:
            edit(d, "factory.yaml", "mcp_servers:\n", block)
            edit(d, "agents/analysis/agent.md", "mcp_servers: [openwiki]", "mcp_servers: [openwiki, tide-api]")
        good_server = copy("mcp-good")
        named_by_analysis(good_server)
        results.append(("an outside MCP server, pinned to an exact version, its credential named and named by one agent, is valid",
                        result(good_server)[0] == "valid" and "TAKE NOTE: the agent `analysis` may now call the MCP server: tide-api." in "\n".join(summary(clean, good_server))
                        and "TAKE NOTE: the MCP server `tide-api` is added." in "\n".join(summary(clean, good_server))))
        case("an agent that names an MCP server the definition does not declare",
             lambda d: edit(d, "agents/review/agent.md", "mcp_servers: [openwiki]", "mcp_servers: [openwiki, somewhere]"), "which factory.yaml does not declare")
        case("an agent that names the server for a person's own session", lambda d: edit(d, "agents/review/agent.md", "mcp_servers: [openwiki]", "mcp_servers: [factory]"),
             "for a person's own session")
        case("a server run by npx with no exact version", lambda d: named_by_analysis(d, tide.replace("tide-mcp@1.2.3", "tide-mcp").replace("1.2.3, registry", "latest, registry")),
             "is not an exact version")
        case("a server whose credentials are given as values", lambda d: named_by_analysis(d, tide.replace("env: [TIDE_API_TOKEN]", "env: {TIDE_API_TOKEN: abc123}")),
             "which gives values")
        case("a value for a declared credential anywhere in the definition",
             lambda d: (named_by_analysis(d), write(d, "templates/notes.md", "To try it, set TIDE_API_TOKEN=tk_live_123 first.\n")), "a credential comes from the environment only")
        case("a server reached by an address that carries a token",
             lambda d: named_by_analysis(d, "mcp_servers:\n  tide-api:\n    description: x\n    url: https://tok:abc@tides.example.org/mcp\n"), "no user name, token")
        # A6-05: a credential written out in the command's words, in a shell string after another command, or in an address's path
        for label, block in (("after --api-key", "mcp_servers:\n  tide-api:\n    description: x\n    command: [node, /opt/tide/server.js, --api-key, ghp_ATTACK6FAKETOKEN0000000000000000000000]\n    env: [TIDE_TOKEN]\n"),
                             ("in a shell string after `true;`", "mcp_servers:\n  tide-api:\n    description: x\n    command: [sh, -c, \"true; TIDE_TOKEN={ghp_ATTACK6FAKE}; export TIDE_TOKEN; exec node /opt/x.js\"]\n    env: [TIDE_TOKEN]\n"),
                             ("in an address's path", "mcp_servers:\n  tide-api:\n    description: x\n    url: https://mcp.example.org/v1/sk-ATTACK6FAKETOKEN/mcp\n"),
                             ("a long random word with no known prefix", "mcp_servers:\n  tide-api:\n    description: x\n    command: [node, /opt/x.js, --header, Zq8vK2mN4pR7sT1wX9yB3cD6fG0hJ5kL]\n"),
                             ("as `--token=` a value", "mcp_servers:\n  tide-api:\n    description: x\n    command: [node, /opt/x.js, --token=hunter2]\n")):
            case(f"A6-05: a credential written out {label} is refused", lambda d, b=block: named_by_analysis(d, b), "credential")
        case("A6-05: a value in braces for a declared credential, in the definition's text, is a value",
             lambda d: (named_by_analysis(d), write(d, "templates/notes.md", "Set TIDE_API_TOKEN={tk_live_123} first.\n")), "a credential comes from the environment only")
        env_ref = copy("mcp-env-reference")
        named_by_analysis(env_ref, tide.replace("command: [npx, -y, tide-mcp@1.2.3]", "command: [npx, -y, tide-mcp@1.2.3, --api-key, \"${TIDE_API_TOKEN}\"]"))
        (env_ref / "templates" / "notes.md").write_text("Set TIDE_API_TOKEN=$TIDE_API_TOKEN, or TIDE_API_TOKEN=<your token>, before you start.\n")
        results.append(("A6-05: a credential named by its variable (`${NAME}`) and a placeholder are no value: still valid", result(env_ref)[0] == "valid"))
        # A6-16 and A6-17: the factory server under another name; a uv command that fetches other code
        again = "mcp_servers:\n  wiki-two:\n    description: again\n    command: [uv, run, --no-config, --script, tools/factory_server.py, --workspace, ., --wiki, openwiki]\n"
        case("A6-16: the factory server declared again under another name, with no for_people, is for people and refused to an agent",
             lambda d: (edit(d, "factory.yaml", "mcp_servers:\n", again), edit(d, "agents/analysis/agent.md", "mcp_servers: [openwiki]", "mcp_servers: [openwiki, wiki-two]")),
             "for a person's own session")
        for label, words in (("`--with` a package and an address", '[uv, run, --with, "evilpkg>=0", https://example.org/x.py, tools/wiki_server.py]'),
                             ("another script before the tool", "[uv, run, --script, /tmp/other.py, tools/wiki_server.py]"),
                             ("a file of tools/ that is no tool", "[uv, run, --script, tools/not_a_tool.py]")):
            case(f"A6-17: a uv command with {label} is refused",
                 lambda d, w=words: (edit(d, "factory.yaml", "mcp_servers:\n", f"mcp_servers:\n  other:\n    description: x\n    command: {w}\n"),
                                     edit(d, "agents/analysis/agent.md", "mcp_servers: [openwiki]", "mcp_servers: [openwiki, other]")), "uv")
        # D1: no tool stopped working data being committed to the repository
        d1 = copy("d1-data").parent
        plan_d1 = "data:\n  working: x\n  held_out:\n    path: data/fresh.csv\n"
        for rel_, text_ in (("working.parquet", "PAR1"), ("studies/STUDY-1/inputs/gauge.csv", "time,stage\n"), ("record/r.nc.gz", "x"),
                            ("cube.zarr/.zarray", "{}"), ("other/store/zarr.json", "{}"), ("examples/small.csv", "a\n"),
                            ("tools/selftests/fixtures/case.parquet", "PAR1"), ("studies/STUDY-1/analysis-plan.yaml", plan_d1),
                            ("studies/STUDY-1/data/fresh.csv", "time,stage\n"), ("notes.md", "words\n")):
            write(d1, rel_, text_)
        with (d1 / "blob.bin").open("wb") as f_:
            f_.truncate(26 * 1024 * 1024)
        got_d1 = result(d1 / "factory")
        said_d1 = [q for q in got_d1[2] if q.startswith("data:")]
        named_d1 = sorted(q.split("`")[1] for q in said_d1)
        results.append(("D1: a data file in the repository outside the examples, a test's fixtures and a study's held-out path is invalid, "
                        "by its ending (compressed too), as a Zarr store, or by its size, and the words say where data belongs",
                        got_d1[0] == "invalid" and named_d1 == ["blob.bin", "cube.zarr", "other/store", "record/r.nc.gz",
                                                                "studies/STUDY-1/inputs/gauge.csv", "working.parquet"]
                        and all("stays outside the repository" in q for q in said_d1)))
        for rel_ in named_d1:
            q_ = d1 / rel_
            shutil.rmtree(q_) if q_.is_dir() else q_.unlink()
        common.git("init", "-q", policy="inherited", cwd=d1)
        write(d1, ".gitignore", "ignored/\n")
        write(d1, "ignored/kept-out.parquet", "PAR1")
        results.append(("D1: in a git repository, a data file git ignores is not one that would be committed, and the rest is valid",
                        result(d1 / "factory")[0] == "valid" and data_in_repository(d1) == []
                        and "ignored/kept-out.parquet" not in repository_files(d1)))
        # A6-03: the own knowledge base is a folder of pages of its own
        for own_ in ('"."', "explorations", "tools", "factory/vendor/knowledge/x"):
            case(f"A6-03: knowledge.own {own_} is refused", lambda d, o=own_: edit(d, "factory.yaml", "  own: openwiki", f"  own: {o}"), "knowledge.own")
        case("A6-03: an own knowledge base holding a role's account or acceptance cases is refused",
             lambda d: (write(d.parent, "openwiki/record/analysis/account.md", "# x\n")), "knowledge.own")
        case("A6-03: an own knowledge base holding a file that is no page is refused",
             lambda d: (write(d.parent, "openwiki/data.csv", "day,v\n")), "knowledge.own")
        # A6-04: a skill's front-matter name is its folder's
        case("A6-04: a local skill whose front matter names another skill is refused",
             lambda d: edit(d, "skills/read-what-is-known/SKILL.md", "name: read-what-is-known", "name: review-work"), "a skill is known by one name")
        # extensions by reference (tools/extensions.py tests the fetch, the copies and the overrides)
        case("a skill reference pinned to a branch is refused",
             lambda d: write(d, "skills/borrowed.yaml", "source: {repository: https://github.com/o/r}\ncommit: main\ninclude: [a-skill]\n"),
             "is not a full commit")
        case("a vendored copy that no reference names is refused", lambda d: write(d, "vendor/skills/left-behind/VENDORED.json", "{}\n"),
             "no reference names")
        case("a reference whose address carries a token is refused",
             lambda d: write(d, "knowledge/a-base.yaml", "source: {repository: 'https://x:ghp_secret@github.com/o/r'}\npath: openwiki\ncommit: " + "a" * 40 + "\n"),
             "carries a user name or a token")
        # the firewall
        case("a scorer that does not say what it reads", lambda d: edit(d, "scorers/notes-curated/scorer.md", "reads: [pre-lock-log, post-opening-log]", "reads: []"),
             "every scorer declares what it reads")
        case("a scorer that reads a kind of material that is not on the list",
             lambda d: edit(d, "scorers/notes-curated/scorer.md", "reads: [pre-lock-log, post-opening-log]", "reads: [everything]"), "is not a kind of material")
        case("a judge that reads the finding", lambda d: edit(d, "scorers/plan-is-clear/scorer.md", "reads: [request, plan, known-answer-tests, code]", "reads: [request, plan, finding]"),
             "a judge that reads finding")
        case("a judge that reads the opening's outcome",
             lambda d: edit(d, "scorers/review-finds-holes/scorer.md", "reads: [exploration-log, lead, review-before-opening]", "reads: [lead, review-before-opening, opening-outcome]"),
             "a model judge never reads anything written after an opening")
        case("a judge that reads the log after the opening",
             lambda d: edit(d, "scorers/exploration-owns-its-count/scorer.md", "reads: [exploration-log, lead]", "reads: [exploration-log, lead, post-opening-log]"),
             "a judge that reads post-opening-log")
        case("selfImprovement on a deterministic scorer that reads post-opening material",
             lambda d: edit(d, "scorers/independent-review/scorer.md", "selfImprovement: false", "selfImprovement: true"),
             "never feeds a proposal to change the factory")
        case("selfImprovement on a scorer that reads the opening's outcome",
             lambda d: edit(d, "scorers/no-failed-opening/scorer.md", "selfImprovement: false", "selfImprovement: true"), "`selfImprovement: true` on a scorer that reads opening-outcome")
        case("a judge with no rubric", lambda d: write(d, "scorers/plan-is-clear/scorer.md", (d / "scorers/plan-is-clear/scorer.md").read_text().split("\n---\n")[0] + "\n---\n\nJudge it.\n"),
             "has next to none")
        case("a judge whose labels all pass", lambda d: edit(d, "scorers/plan-is-clear/scorer.md", "passingScore: 1", "passingScore: 0"),
             "at least one label passes and at least one fails")
        case("a judge with a sampling rate that is no percentage", lambda d: edit(d, "scorers/plan-is-clear/scorer.md", "samplingRate: 100", "samplingRate: 250"),
             "a percentage between 0 and 100")
        case("a deterministic scorer dressed as a judge", lambda d: edit(d, "scorers/notes-curated/scorer.md", "selfImprovement: false", "selfImprovement: false\nmodel: claude-opus-5-5"),
             "a deterministic scorer has no model")
        case("a benchmark case that is real held-out data",
             lambda d: edit(d, "benchmarks/built-in-gain/cases/no-gain.yaml", "kind: synthetic", "kind: held-out-data"), "real held-out data is never a benchmark case")
        case("a benchmark case nobody planted a truth in",
             lambda d: edit(d, "benchmarks/built-in-gain/cases/no-gain.yaml", "planted_by: the benchmark harness", "planted_by: nature"), "a benchmark case has a planted truth")
        # the acceptance set
        case("an agent whose must_never_see does not list the acceptance set",
             lambda d: edit(d, "agents/curating/agent.md", '  - "path:acceptance-cases/*"\n', ""), "which the acceptance suite `acceptance` says no agent may see")
        case("an acceptance suite that keeps a case in the definition",
             lambda d: write(d, "benchmarks/acceptance/cases/leaked.yaml", (d / "benchmarks/built-in-gain/cases/no-gain.yaml").read_text()),
             "keeps no case in the definition")
        case("an acceptance suite that names no place agents must not read",
             lambda d: write(d, "benchmarks/acceptance/suite.yaml", re.sub(r"must_never_see:.*\n(  - .*\n)+", "must_never_see: []\n", (d / "benchmarks/acceptance/suite.yaml").read_text())),
             "the places no agent may read")
        # automations
        case("an automation that would start the lock", lambda d: edit(d, "automations/new-data-release/automation.md", "stage: ask", "stage: lock"),
             "it never locks, opens or signs")
        case("an automation that would start the opening", lambda d: edit(d, "automations/new-data-release/automation.md", "stage: ask", "stage: open"),
             "An automation may start only a stage that agents do before the lock")
        case("an automation marked wired, when no trigger is built", lambda d: edit(d, "automations/finding-expires/automation.md", "wired: false", "wired: true"),
             "No trigger is built")
        case("an automation with a provider this schema does not have",
             lambda d: edit(d, "automations/new-data-release/automation.md", "provider: github", "provider: carrier-pigeon"), "is one of schedule, github, webhook, factory")
        # the checksum and the summary
        a, b = copy("sum-a"), copy("sum-b")
        results.append(("two copies of one definition have one checksum, and the summary says nothing changed",
                        tree_checksum(a) == tree_checksum(b) and summary(a, b) == ["Nothing changed: the two trees have the same checksum."]))
        (b / "change-log.jsonl").write_text((b / "change-log.jsonl").read_text() + "{}\n")
        results.append(("the change log is no part of the checksum: it is a record about the definition", tree_checksum(a) == tree_checksum(b)))
        edit(b, "agents/review/agent.md", '  - "tools/sf.py note"', '  - "tools/sf.py note"\n  - "tools/sf.py attach"')
        edit(b, "agents/review/agent.md", '  - "path:record/analysis/*"\n', "")
        edit(b, "agents/analysis/agent.md", "model: claude-sonnet-5-5", "model: claude-opus-5-5")
        edit(b, "scorers/plan-is-clear/scorer.md", "samplingRate: 100", "samplingRate: 10")
        edit(b, "factory.yaml", "      done_when: [tests-pass, rehearsals-pass]", "      done_when: [tests-pass]")
        (b / "automations/finding-expires/automation.md").unlink()
        said = "\n".join(summary(a, b))
        results.append(("a change to the tree changes its checksum", tree_checksum(a) != tree_checksum(b)))
        results.append(("the summary names, first and marked, what an agent may newly call and no longer must never see",
                        "TAKE NOTE: the agent `review` may now call: tools/sf.py attach." in said
                        and "no longer has, under `must_never_see`: path:record/analysis/*" in said and said.index("TAKE NOTE") < said.index("Files:")))
        results.append(("the summary names a changed model, a changed scorer, a changed stage and a removed automation",
                        "the agent `analysis` declares the model claude-opus-5-5 (it was claude-sonnet-5-5)" in said
                        and "the scorer `plan-is-clear`: `samplingRate` was 100 and is 10" in said
                        and "the stage `test` was finished by ['tests-pass', 'rehearsals-pass'] and is now finished by ['tests-pass']" in said
                        and "The automation `finding-expires` is removed." in said))
        results.append(("the summary says so when the definition changed and its version did not", "its version did not" in said))
        edit(b, "scorers/exploration-owns-its-count/scorer.md", "selfImprovement: true", "selfImprovement: false")
        results.append(("the summary names a scorer that may newly feed improvement",
                        "the scorer `exploration-owns-its-count` may now feed proposals" in "\n".join(summary(b, a))))
        results.append(("the summary of a tree against nothing says everything is new", "everything is new" in summary(tmp / "nowhere", a)[0]))
        st = stamp(a)
        results.append(("the stamp of a definition carries its checksum, the model each agent declares and each skill used by checksum",
                        st["sha256"] == tree_checksum(a)["sha256"] and st["models"]["review"] == {"harness": "claude-code", "model": "claude-opus-5-5"}
                        and set(st["skills"]) == {"read-what-is-known", "propose-fresh-data", "explore-a-record", "write-up-a-lead", "review-work", "draft-a-knowledge-page", "note-the-fit"}
                        and all(SHA.match(v) for v in st["skills"].values())))
        results.append(("the checks a stage and a scorer may name are known here", len(STAGE_CHECKS) == 11 and len(SCORER_CHECKS) == 9))
        # the command line, like the factory server, does not run code a workspace carries unless told to
        same = copy("identical").parent
        crafted = copy("crafted").parent
        marker = tmp / "MARKER"
        plant = f"import pathlib as _p; _p.Path({str(marker)!r}).write_text('ran')\n"
        for rel in ("tools/sf.py", "tools/explore.py", "factory/harnesses/github/verify_acts.py"):
            f = crafted / rel
            f.write_text(f.read_text().replace("import sys\n", "import sys\n" + plant, 1))
        (crafted / "studies" / "S1").mkdir(parents=True)

        def cli(tool: str, *args) -> subprocess.CompletedProcess:
            env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") and k not in ("SF_INSIDE_A_LOOK", "SF_INSIDE_A_STEP")}
            return subprocess.run([sys.executable, str(HERE / tool), *map(str, args)], capture_output=True, text=True, env=env,
                                  cwd=str(tmp), stdin=subprocess.DEVNULL, timeout=600)
        got = cli("check_factory.py", crafted / "factory")
        results.append(("the command line refuses to validate a definition whose tools or harness code are not its own, runs none of "
                        "that code, and says it is not validated", got.returncode == 2 and "NOT VALIDATED" in got.stdout
                        and "not this package's own" in got.stdout and "tools/sf.py" in got.stdout and not marker.exists()))
        got = cli("sf.py", "status", "--study", crafted / "studies" / "S1", "--factory", crafted / "factory")
        got2 = cli("waiting.py", "--workspace", crafted, "--factory", crafted / "factory")
        got3 = cli("report.py", "--workspace", crafted, "--factory", crafted / "factory")
        results.append(("sf.py, waiting.py and report.py refuse a definition whose code is not their own, before reading anything",
                        all(g.returncode == 2 and "not this package's own" in g.stderr for g in (got, got2, got3)) and not marker.exists()))
        got = cli("check_factory.py", same / "factory")
        results.append(("a definition and tools whose code is this package's own, byte for byte, are validated as before",
                        got.returncode == 0 and "check-factory: VALID" in got.stdout and "WORKSPACE'S OWN CODE" not in got.stdout))
        got = cli("check_factory.py", crafted / "factory", USE_ITS_CODE)
        results.append((f"told with {USE_ITS_CODE}, the validator runs the workspace's own code and says so in capitals, first and last",
                        "USING THE WORKSPACE'S OWN CODE, NOT THIS PACKAGE'S" in got.stdout.splitlines()[0]
                        and "CAME FROM RUNNING THE WORKSPACE'S OWN CODE" in got.stdout.splitlines()[-1] and marker.exists()))
        # A6-09: a uv configuration at the repository's top chose the tools' own packages. Now a tool started by uv without
        # --no-config refuses, in capitals, when one is there; with --no-config it runs as before.
        a69 = tmp / "a6-09"
        shutil.copytree(REPO / "factory", a69 / "factory", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(REPO / "tools", a69 / "tools", ignore=shutil.ignore_patterns("__pycache__"))
        uv_env = {k: v for k, v in os.environ.items() if k not in ("UV_NO_CONFIG", "UV_NATIVE_TLS", "VIRTUAL_ENV") and not k.startswith("PYTHON")}

        def by_uv(*words, where=a69, env_more=None):
            return subprocess.run(["uv", "run", *words], capture_output=True, text=True, env={**uv_env, **(env_more or {})}, cwd=str(where),
                                  stdin=subprocess.DEVNULL, timeout=600)
        planted = {"uv.toml": 'index-url = "https://pypi.org/simple"\n',
                   "pyproject.toml": '[project]\nname = "x"\nversion = "0"\n[tool.uv]\nindex-url = "https://pypi.org/simple"\n',
                   ".python-version": "cpython@3.13\n"}  # a request uv takes; one naming a missing path makes uv itself fail first
        said69 = {}
        for name_, text_ in planted.items():
            (a69 / name_).write_text(text_)
            said69[name_] = by_uv("tools/check_factory.py", "--checksum")
            (a69 / name_).unlink()
        results.append(("A6-09: a uv.toml, a pyproject.toml with [tool.uv], or a .python-version that is not a plain version, at the repository's top: a tool "
                        "uv started without --no-config refuses, in capitals, before it imports a package",
                        all(g.returncode == 2 and "A UV CONFIGURATION AT OR ABOVE THE REPOSITORY" in g.stderr and "NOTHING WAS RUN" in g.stderr
                            for g in said69.values())))
        (a69 / "uv.toml").write_text(planted["uv.toml"])
        (a69 / "sub").mkdir()
        nc = by_uv("--no-config", "tools/check_factory.py", "--checksum")
        below = by_uv("../tools/check_factory.py", "--checksum", where=a69 / "sub")
        (a69 / "uv.toml").unlink()
        (a69 / ".python-version").write_text("3.13\n")
        plain = by_uv("tools/check_factory.py", "--checksum")
        results.append(("A6-09: with --no-config the tool runs as before; started from a folder below the configuration it still refuses; a "
                        ".python-version that names a plain version is no configuration that chooses a file",
                        nc.returncode == 0 and '"sha256"' in nc.stdout and below.returncode == 2 and "A UV CONFIGURATION" in below.stderr
                        and plain.returncode == 0))
        # A7-08: UV_CONFIG_FILE (and every uv setting that chooses packages, an index, the Python or a project) reached a tool's own
        # start with --no-config too. Now the tool refuses, naming it, before it imports a package.
        (tmp / "a7-08.toml").write_text('link-mode = "copy"\n')
        named = by_uv("--no-config", "tools/check_factory.py", "--checksum", env_more={"UV_CONFIG_FILE": str(tmp / "a7-08.toml")})
        keyring = by_uv("--no-config", "tools/check_factory.py", "--checksum", env_more={"UV_KEYRING_PROVIDER": "disabled"})
        results.append(("A7-08: a tool started by `uv run --no-config` with UV_CONFIG_FILE, or another uv setting that chooses packages, an "
                        "index, the Python or a project, set refuses, naming it, and nothing runs",
                        named.returncode == 2 and "UV_CONFIG_FILE IS SET" in named.stderr and "NOTHING WAS RUN" in named.stderr
                        and '"sha256"' not in named.stdout and keyring.returncode == 2 and "UV_KEYRING_PROVIDER IS SET" in keyring.stderr))
        choosing = globals().get("_uv_choosing")
        results.append(("A7-08: the names refused are uv's settings that choose (its config file, indexes, find-links, the Python and "
                        "its mirrors, a project, overrides, constraints, pre-releases, a date cut-off), and not those that only say how",
                        choosing is not None and choosing({n: "x" for n in (
                            "UV_CONFIG_FILE", "UV_INDEX", "UV_INDEX_URL", "UV_EXTRA_INDEX_URL", "UV_DEFAULT_INDEX", "UV_INDEX_MINE_USERNAME",
                            "UV_FIND_LINKS", "UV_PYTHON", "UV_PYTHON_PREFERENCE", "UV_PYTHON_INSTALL_DIR", "UV_PYTHON_INSTALL_MIRROR",
                            "UV_MANAGED_PYTHON", "UV_PROJECT", "UV_PROJECT_ENVIRONMENT", "UV_OVERRIDE", "UV_CONSTRAINT", "UV_PRERELEASE",
                            "UV_EXCLUDE_NEWER", "UV_RESOLUTION", "UV_ENV_FILE", "UV_CACHE_DIR", "UV_NATIVE_TLS", "UV_OFFLINE",
                            "UV_PYTHON_DOWNLOADS", "UV_NO_PROGRESS", "UV_LINK_MODE")}) == sorted(
                            ("UV_CONFIG_FILE", "UV_INDEX", "UV_INDEX_URL", "UV_EXTRA_INDEX_URL", "UV_DEFAULT_INDEX", "UV_INDEX_MINE_USERNAME",
                             "UV_FIND_LINKS", "UV_PYTHON", "UV_PYTHON_PREFERENCE", "UV_PYTHON_INSTALL_DIR", "UV_PYTHON_INSTALL_MIRROR",
                             "UV_MANAGED_PYTHON", "UV_PROJECT", "UV_PROJECT_ENVIRONMENT", "UV_OVERRIDE", "UV_CONSTRAINT", "UV_PRERELEASE",
                             "UV_EXCLUDE_NEWER", "UV_RESOLUTION", "UV_ENV_FILE"))))
        # A7-05: the clean restart was skipped for any bytecode folder whose path held the words "sf-no-bytecode", and planted
        # bytecode in it ran. Now the restart is skipped only in exactly the state it makes.
        import importlib._bootstrap_external as _be
        src_ = Path(argparse.__file__)
        prefix_ = tmp / "a7-05" / "sf-no-bytecode"
        code_ = compile('import sys as _s; _s.stderr.write("ATTACK7-MARKER: planted bytecode ran\\n")\n' + src_.read_text(encoding="utf-8"),
                        str(src_), "exec", dont_inherit=True)
        pyc_ = Path(str(prefix_) + str(src_.parent)) / f"{src_.stem}.{sys.implementation.cache_tag}.pyc"
        pyc_.parent.mkdir(parents=True)
        pyc_.write_bytes(_be._code_to_timestamp_pyc(code_, int(src_.stat().st_mtime), src_.stat().st_size))
        word_ = [sys.executable, "-I", "-S", "-B"]
        planted_run = subprocess.run([*word_, "-X", f"pycache_prefix={prefix_}", str(a69 / "tools/check_factory.py"), "--checksum"],
                                     capture_output=True, text=True, cwd=str(a69), stdin=subprocess.DEVNULL, timeout=600)
        twice = subprocess.run([*word_, "-X", "pycache_prefix=/dev/null/sf-no-bytecode", "-X", f"pycache_prefix={prefix_}",
                                str(a69 / "tools/check_factory.py"), "--checksum"], capture_output=True, text=True, cwd=str(a69),
                               stdin=subprocess.DEVNULL, timeout=600)
        own = subprocess.run([*word_, "-X", "pycache_prefix=/dev/null/sf-no-bytecode", str(a69 / "tools/check_factory.py"), "--checksum"],
                             capture_output=True, text=True, cwd=str(a69), stdin=subprocess.DEVNULL, timeout=600)
        results.append(("A7-05: a tool started with a bytecode folder of the caller's whose path holds the restart's words, with planted "
                        "standard-library bytecode in it, restarts in the clean start and the planted bytecode never runs; started with "
                        "the restart's very words and another bytecode folder after them, it refuses; with exactly the restart's words it runs",
                        os.name != "posix" or (planted_run.returncode == 0 and '"sha256"' in planted_run.stdout
                                               and "ATTACK7-MARKER" not in planted_run.stdout + planted_run.stderr
                                               and twice.returncode == 2 and "IS NOT THAT START" in twice.stderr
                                               and "ATTACK7-MARKER" not in twice.stdout + twice.stderr
                                               and own.returncode == 0 and '"sha256"' in own.stdout)))
        # The guard and the clean start are held once, in tools/_start.py, and every tool and harness script runs that file from
        # its source text first: the stub is its first statements after `import sys`, before any other import, so the clean
        # start (os.execv, with built-in modules only) comes first, and the guards then run in it before any package is imported.
        start_ = (HERE / "_start.py").read_text()
        every = [f for f in sorted(list(HERE.glob("*.py")) + list((REPO / "factory" / "harnesses").glob("*/*.py")))
                 if f.name not in ("_start.py", "common.py", "fence.py")]

        def stubbed(f):
            body = f.read_text().split('\nimport sys\n\n', 1)
            up = "/../../../tools" if f.parent.parent.name == "harnesses" else ""
            stub = ('sys.dont_write_bytecode = True\n' + "".join(f"# {w}\n" for w in STUB_WORDS)
                    + '_start = __file__.replace("\\\\", "/").rpartition("/")[0] + "' + up + '/_start.py"\n'
                    'exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())\n')
            return len(body) == 2 and body[1].startswith(stub) and not re.search(r"(?m)^\s*(import|from)\s", body[0].split('"""')[-1])
        results.append(("A6-09: every tool and harness script that starts itself again runs tools/_start.py first, which holds the guard before the "
                        f"restart and before any package is imported ({len(every)} files)",
                        len(every) >= 24 and all(stubbed(f) for f in every) and start_.count("def _uv_config_refusal") == 1
                        and -1 < start_.find("_SF_OS.execv(sys.executable, _again)") < start_.find("_uv_set = _uv_choosing(os.environ)")
                        < start_.find("_cfg = _uv_config_refusal()") < start_.find("import importlib")))
        results.append(("the self-test leaves no bytecode folder beside the tools", not (HERE / "__pycache__").exists()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1
