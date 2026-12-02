# The self-test of tools/check_words.py. Not a tool and not a module of its own: `check_words.py --selftest` runs this
# file from its source text in check_words.py's own globals, so every name here is the tool's.

def selftest(root: Path) -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="check-words-")).resolve()
    try:
        def repo(name: str, files: dict) -> Path:
            d = tmp / name
            (d / "tools").mkdir(parents=True)
            shutil.copyfile(root / MAP, d / MAP)
            for rel, text in files.items():
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                (d / rel).write_text(text)
            return d

        def case(name: str, files: dict, expect: str | None) -> None:
            got = problems(repo(f"case-{len(results)}", files))
            results.append((name, got == [] if expect is None else any(expect in q for q in got)))

        results.append(("this repository speaks the one vocabulary (the validator's words rule passes)", problems(root) == []))
        m = load(root)
        results.append(("the map names what it checks and refuses something for every renamed idea",
                        "tools" in m["checked"] and "docs" in m["checked"] and len(m["words"]) >= 15))
        case("an old command in a doc is refused", {"docs/x.md": "Run `sf.py request-lock` first.\n"}, "docs/x.md:1: the old word `lock`")
        case("an old log kind in a tool is refused", {"tools/t.py": 'KIND = "lead.recorded"\n'}, "the old word `lead`")
        case("an old field in an identifier is refused, inside a longer name", {"tools/t.py": "receipt_sha = None\n"}, "the old word `receipt`")
        case("an old word in a skill is refused, in capitals too", {"factory/skills/s/SKILL.md": "THE STEWARD SIGNS\n"}, "`STEWARD`")
        case("an old word in an agent file is refused", {".claude/agents/a.md": "keep the fence up\n"}, "`fence`")
        case("a look is refused, and the one word is named", {"examples/e.md": "Each look is logged.\n"}, "the one word is now: analysis")
        case("fresh data and set aside are refused", {"docs/y.md": "the fresh data\n", "docs/z.md": "data set aside\n"}, "set aside")
        case("an old standing is refused", {"docs/s.md": "it stands `merge found, people not verified`\n"}, "merge found")
        case("an old answer of the decision is refused", {"tools/a.py": 'ANSWERS = ("worth-confirming",)\n'}, "worth-confirming")
        case("an old factory version word is refused", {"docs/v.md": "since definition 0.50.0\n"}, "`definition 0.50`")
        case("English that is no old word stands: a verb, another program's lock, Landlock", {
            "docs/ok.md": "Look at each figure; it leads to a choice. Landlock keeps it. uv.lock and LOCK_EX are not ours.\n"
                          "The defence holds, and nothing is blocked or clocked.\n"}, None)
        case("the map itself may hold the old words", {}, None)
        case("the change log's records before 0.51.0 are history; a later one is checked", {
            HISTORY: json.dumps({"change": "the lock", "context": {"definition_version": "0.50.0"}}) + "\n"
                     + json.dumps({"change": "the lock", "context": {"definition_version": "0.51.0"}}) + "\n"}, f"{HISTORY}:2")
        h = repo("history-only", {HISTORY: json.dumps({"change": "the lock", "context": {"definition_version": "0.50.0"}}) + "\n"})
        results.append(("a record before 0.51.0 alone is not refused", problems(h) == []))
        outside = repo("outside", {"studies/S/request.md": "the lead in the water\n", "notebooks/n.md": "a look\n"})
        results.append(("a place the map does not check is not read (a study's own request, a notebook)", problems(outside) == []))
        results.append(("without the map nothing passes", problems(tmp / "nowhere") != []))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in results:
        print(("PASS " if passed else "FAIL ") + name)
    n = sum(1 for _, passed in results if passed)
    print(f"selftest: {'PASS' if n == len(results) else 'FAIL'} ({n} of {len(results)})")
    return 0 if n == len(results) else 1
