# The self-test of tools/check_words.py. Not a tool and not a module of its own: `check_words.py --selftest` runs this
# file from its source text in check_words.py's own globals, so every name here is the tool's.

def selftest(root: Path) -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="check-words-")).resolve()
    try:
        def repo(name: str, files: dict, own: bool = True) -> Path:
            """A repository: the factory's own (its factory.yaml has the factory's name), or a group's copy (a pin, its own name)."""
            d = tmp / name
            (d / "tools").mkdir(parents=True)
            (d / "factory").mkdir()
            shutil.copyfile(root / MAP, d / MAP)
            (d / "factory" / "factory.yaml").write_text("name: science-factory\n" if own else "name: a-field-factory\n")
            if not own:
                (d / "factory-pin.yaml").write_text("repository: example/science-factory\n")
            for rel, text in files.items():
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                (d / rel).write_text(text)
            return d

        def old(text: str) -> str:
            """An old word written split by `|`, so that this file holds none whole (the rule reads this file too)."""
            return text.replace("|", "")

        def case(name: str, files: dict, expect: str | None, own: bool = True) -> None:
            name, files = old(name), {old(rel): old(text) for rel, text in files.items()}
            expect = old(expect) if expect else expect
            got = problems(repo(f"case-{len(results)}", files, own))
            results.append((name, got == [] if expect is None else any(expect in q for q in got)))

        results.append(("this repository speaks the one vocabulary (the validator's words rule passes)", problems(root) == []))
        m = load(root)
        results.append(("the map names what it reads, what the factory ships, and refuses something for every renamed idea",
                        "openwiki" in m["checked"] and "tools" in m["shipped"] and "docs" in m["home"] and "openwiki" not in m["shipped"] + m["home"]
                        and len(m["words"]) >= 15 and all(a is not None for w in m["words"] for k in ("names", "refuse") for _, a, _ in w[k])))
        results.append(("this repository is the factory's own; a copy with a pin or another name is a group's",
                        is_home(root, m) and not is_home(repo("pinned", {}, own=False), m)))
        # the old names: refused in every file read, a group's own too
        case("an old command in a doc is refused, and the message names what it is now",
             {"docs/x.md": "Run `sf.py lo|ck` first.\n"}, "docs/x.md:1: `sf.py lo|ck` is an old name of the factory's; since factory version 0.51.0 it is `sf.py record-registration`")
        case("an old log kind in a tool is refused", {"tools/t.py": 'KIND = "le|ad.recorded"\n'}, "`le|ad.recorded` is an old name")
        case("an old field in an identifier is refused, inside a longer name", {"tools/t.py": "re|ceipt_sha = None\n"}, "`re|ceipt_sha` is an old name")
        case("an old identifier is refused, and its new form named", {"docs/i.md": "as LO|OK-004 showed\n"}, "since factory version 0.51.0 it is `A-004`")
        case("an old name in a group's own wiki page is refused", {"openwiki/p.md": "Run `explore.py lo|ok` once more.\n"}, "openwiki/p.md:1: `explore.py lo|ok`", own=False)
        case("an old name in a group's own method is refused", {"methods/ours/m.py": 'if kind == "lo|ck.recorded":\n'}, "methods/ours/m.py:1: `lo|ck.recorded`", own=False)
        case("an old answer of the decision is refused", {"tools/a.py": 'ANSWERS = ("wo|rth-confirming",)\n'}, "wo|rth-confirming")
        # the old words: refused in the files the factory ships
        case("an old word in a skill is refused, in capitals too", {"factory/skills/s/SKILL.md": "THE ST|EWARD SIGNS\n"}, "`ST|EWARD` is an old word, in a file the factory ships")
        case("an old word in an agent file is refused, and the word now named", {".claude/agents/a.md": "keep the fe|nce up\n"}, "the factory's word now is `sandbox`")
        case("an old word in the factory's own example is refused", {"examples/e.md": "Each lo|ok is logged.\n"}, "the factory's word now is `analysis`")
        case("fr|esh data and se|t aside are refused in the factory's docs", {"docs/y.md": "the fr|esh data\n", "docs/z.md": "data se|t aside\n"}, "se|t aside")
        case("an old phrase wrapped onto the next line is refused, in a page and in a string carried on",
             {"docs/w.md": "the data was set\nas|ide before any analysis\n"}, "docs/w.md:1:")
        case("a wrapped string in a tool is read across the break", {"tools/w.py": 'MSG = ("the proposal of the fre|sh "\n       "data says")\n'}, "tools/w.py:1:")
        case("an old word right after a regular expression's escape is refused", {"tools/r.py": 'NAMED = re.compile(r"\\bLO|OK-\\d{3}")\n'}, "`LO|OK")
        case("an old standing is refused", {"docs/s.md": "it stands `me|rge found, people not verified`\n"}, "me|rge found")
        case("an old factory version word is refused", {"docs/v.md": "since de|finition 0.50.0\n"}, "`de|finition 0.50`")
        case("the factory's tools in a group's copy still refuse an old word", {"tools/t.py": "# the lo|ck\n"}, "tools/t.py:1: `lo|ck` is an old word", own=False)
        case("English that is no old word stands: a verb, another program's lo|ck, La|ndlock", {
            "docs/ok.md": "Lo|ok at each figure; it leads to a choice. La|ndlock keeps it. uv.lo|ck and LO|CK_EX are not ours.\n"
                          "The defence holds, and nothing is blocked or clocked. Opening the pull request comes after opening a file, and "
                          "DuckDB's lo|ck_configuration fixes its settings.\n"}, None)
        # everyday English in a field: a group's own wiki page, docs, README and methods are theirs to write
        everyday = ("# Field notes\n\nTake a lo|ok at the gauge first. A quick lo|ok shows the drift. Have a closer lo|ok at May.\n"
                    "Le|ad author: the station's hydrologist. The samples were analysed for le|ad (Pb); the le|ad time is a day.\n"
                    "Each band has its spectral sig|nature. The soil's vo|id ratio is 0.4. A fe|nce keeps cattle out of the plot.\n"
                    "Sp|ent fuel is stored on site. We se|t as|ide 20 percent of the sites. Fr|esh data from the 2025 campaign arrive in May.\n"
                    "The lo|ck-in amplifier reads the signal; the moon is tidally lo|cked. The data ste|wards keep the archive,\n"
                    "on rec|eipt of the samples. Ti|dy data has one row per reading. The op|ening of the inlet was cleared;\n"
                    "wait thi|rty seconds before the next reading. So| what does the trend mean? We se|t the\nbad days as|ide.\n")
        case("a group's own wiki page of everyday English stands, in the factory's own repository",
             {"openwiki/field-notes.md": everyday, "methods/ours/notes.md": everyday}, None)
        case("a group's own docs, README, AGENTS.md, examples, workflows and wiki of everyday English stand, in a group's copy",
             {"docs/field.md": everyday, "README.md": everyday, "AGENTS.md": everyday, "examples/ours/README.md": everyday,
              ".github/workflows/ours.yml": "# " + everyday.replace("\n", "\n# "), "openwiki/field-notes.md": everyday}, None, own=False)
        case("the same English in the factory's own docs is refused, which the factory ships", {"docs/field.md": everyday}, "docs/field.md:3:")
        case("the map itself may hold the old words", {}, None)
        case("the change log's records before 0.51.0 are history; a later one is checked", {
            HISTORY: json.dumps({"change": "the lo|ck", "context": {"definition_version": "0.50.0"}}) + "\n"
                     + json.dumps({"change": "the lo|ck", "context": {"definition_version": "0.51.0"}}) + "\n"}, f"{HISTORY}:2")
        h = repo("history-only", {HISTORY: json.dumps({"change": old("the lo|ck"), "context": {"definition_version": "0.50.0"}}) + "\n"})
        results.append(("a record before 0.51.0 alone is not refused", problems(h) == []))
        outside = repo("outside", {"studies/S/request.md": old("Run `sf.py lo|ck`\n"), "notebooks/n.md": old("a lo|ok.run\n")})
        results.append(("a place the map does not read is not read (a study's own request, a notebook)", problems(outside) == []))
        results.append(("without the map nothing passes", problems(tmp / "nowhere") != []))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in results:
        print(("PASS " if passed else "FAIL ") + name)
    n = sum(1 for _, passed in results if passed)
    print(f"selftest: {'PASS' if n == len(results) else 'FAIL'} ({n} of {len(results)})")
    return 0 if n == len(results) else 1
