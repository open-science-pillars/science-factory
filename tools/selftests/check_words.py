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

        def old(text: str) -> str:
            """An old word written split by `|`, so that this file holds none whole (the rule reads this file too)."""
            return text.replace("|", "")

        def case(name: str, files: dict, expect: str | None) -> None:
            name, files = old(name), {old(rel): old(text) for rel, text in files.items()}
            expect = old(expect) if expect else expect
            got = problems(repo(f"case-{len(results)}", files))
            results.append((name, got == [] if expect is None else any(expect in q for q in got)))

        results.append(("this repository speaks the one vocabulary (the validator's words rule passes)", problems(root) == []))
        m = load(root)
        results.append(("the map names what it checks and refuses something for every renamed idea",
                        "tools" in m["checked"] and "docs" in m["checked"] and len(m["words"]) >= 15))
        case("an old command in a doc is refused", {"docs/x.md": "Run `sf.py request-lo|ck` first.\n"}, "docs/x.md:1: the old word `lo|ck`")
        case("an old log kind in a tool is refused", {"tools/t.py": 'KIND = "le|ad.recorded"\n'}, "the old word `le|ad`")
        case("an old field in an identifier is refused, inside a longer name", {"tools/t.py": "re|ceipt_sha = None\n"}, "the old word `re|ceipt`")
        case("an old word in a skill is refused, in capitals too", {"factory/skills/s/SKILL.md": "THE ST|EWARD SIGNS\n"}, "`ST|EWARD`")
        case("an old word in an agent file is refused", {".claude/agents/a.md": "keep the fe|nce up\n"}, "`fe|nce`")
        case("a lo|ok is refused, and the one word is named", {"examples/e.md": "Each lo|ok is logged.\n"}, "the one word is now: analysis")
        case("fr|esh data and se|t aside are refused", {"docs/y.md": "the fr|esh data\n", "docs/z.md": "data se|t aside\n"}, "se|t aside")
        case("an old phrase wrapped onto the next line is refused, in a page and in a string carried on",
             {"docs/w.md": "the data was set\nas|ide before any analysis\n"}, "docs/w.md:1:")
        case("a wrapped string in a tool is read across the break", {"tools/w.py": 'MSG = ("the proposal of the fre|sh "\n       "data says")\n'}, "tools/w.py:1:")
        case("an old word right after a regular expression's escape is refused", {"tools/r.py": 'NAMED = re.compile(r"\\bLO|OK-\\d{3}")\n'}, "`LO|OK`")
        case("an old standing is refused", {"docs/s.md": "it stands `me|rge found, people not verified`\n"}, "me|rge found")
        case("an old answer of the decision is refused", {"tools/a.py": 'ANSWERS = ("wo|rth-confirming",)\n'}, "wo|rth-confirming")
        case("an old factory version word is refused", {"docs/v.md": "since de|finition 0.50.0\n"}, "`de|finition 0.50`")
        case("English that is no old word stands: a verb, another program's lo|ck, La|ndlock", {
            "docs/ok.md": "Lo|ok at each figure; it leads to a choice. La|ndlock keeps it. uv.lo|ck and LO|CK_EX are not ours.\n"
                          "The defence holds, and nothing is blocked or clocked.\n"}, None)
        case("the map itself may hold the old words", {}, None)
        case("the change log's records before 0.51.0 are history; a later one is checked", {
            HISTORY: json.dumps({"change": "the lo|ck", "context": {"definition_version": "0.50.0"}}) + "\n"
                     + json.dumps({"change": "the lo|ck", "context": {"definition_version": "0.51.0"}}) + "\n"}, f"{HISTORY}:2")
        h = repo("history-only", {HISTORY: json.dumps({"change": old("the lo|ck"), "context": {"definition_version": "0.50.0"}}) + "\n"})
        results.append(("a record before 0.51.0 alone is not refused", problems(h) == []))
        outside = repo("outside", {"studies/S/request.md": old("the le|ad in the water\n"), "notebooks/n.md": old("a lo|ok\n")})
        results.append(("a place the map does not check is not read (a study's own request, a notebook)", problems(outside) == []))
        results.append(("without the map nothing passes", problems(tmp / "nowhere") != []))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in results:
        print(("PASS " if passed else "FAIL ") + name)
    n = sum(1 for _, passed in results if passed)
    print(f"selftest: {'PASS' if n == len(results) else 'FAIL'} ({n} of {len(results)})")
    return 0 if n == len(results) else 1
