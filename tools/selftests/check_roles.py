# The self-test of tools/check_roles.py, moved out of it unchanged. Not a tool and not a module of its own: `check_roles.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in check_roles.py's own globals, so every name here is the tool's, as it was when this stood in the file.

def selftest(root: Path) -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="check-roles-")).resolve()
    try:
        def copy(name: str) -> Path:
            d = tmp / name
            for sub in ("agents", "skills"):
                shutil.copytree(definition_of(root) / sub, d / "factory" / sub)
            (d / "tools").mkdir()
            for f in (root / "tools").rglob("*.py"):  # the tools, their parts and their self-tests
                (d / f.relative_to(root)).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, d / f.relative_to(root))
            shutil.copyfile(definition_of(root) / "factory.yaml", d / "factory" / "factory.yaml")
            return d

        def edit(d: Path, rel: str, old: str, new: str) -> None:
            f = d / rel
            text = f.read_text()
            assert old in text, (rel, old)
            f.write_text(text.replace(old, new, 1))

        def case(name: str, change, expect: str) -> None:
            d = copy(f"case-{len(results)}")
            change(d)
            got = problems(d)
            results.append((name, any(expect in q for q in got)))

        results.append(("the repository's own agent files and factory.yaml agree", problems(copy("clean")) == []))
        case("a role factory.yaml names has no file", lambda d: (d / "factory/agents/curating/agent.md").unlink(), "curating/agent.md does not exist")
        case("a role file factory.yaml does not name", lambda d: shutil.copytree(d / "factory/agents/review", d / "factory/agents/auditing"),
             "a role the `agents` block of factory.yaml does not name")
        case("factory.yaml changes what a role does and the role file is not changed",
             lambda d: edit(d, "factory/factory.yaml", "relays questions, keeps the study moving", "relays questions and decides what counts"),
             "does not quote what factory.yaml says under `does`")
        case("a role file changes its quotation of factory.yaml",
             lambda d: edit(d, "factory/agents/review/agent.md", "and records approve or block", "and approves"), "does not quote what factory.yaml says under `does`")
        case("a role file drops what factory.yaml says it may not do",
             lambda d: edit(d, "factory/agents/curating/agent.md", 'It may not: "merge or sign".', ""), "under `may_not`")
        case("a role file drops what factory.yaml says it must be",
             lambda d: edit(d, "factory/agents/review/agent.md", 'It must: "have done none of this study".', ""), "under `must`")
        case("the analyst role no longer lists held-out data as never seen",
             lambda d: edit(d, "factory/agents/analyst/agent.md", '  - "held-out data before it is unblinded"\n', ""), "`must_never_see` does not list it")
        case("a role may call the registration", lambda d: edit(d, "factory/agents/coordinating/agent.md", '  - "tools/sf.py close"', '  - "tools/sf.py close"\n  - "tools/sf.py record-registration"'),
             "an act of people")
        case("a role may call the sign-off", lambda d: edit(d, "factory/agents/curating/agent.md", '  - "tools/sf.py resolve"', '  - "tools/sf.py resolve"\n  - "tools/sf.py record-sign-off"'),
             "an act of people")
        case("a role may record a person's decision on a preliminary result", lambda d: edit(d, "factory/agents/coordinating/agent.md", '  - "tools/sf.py close"', '  - "tools/sf.py close"\n  - "tools/explore.py decision"'),
             "an act of people")
        case("the review role may run an analysis", lambda d: edit(d, "factory/agents/review/agent.md", '  - "tools/explore.py recheck"', '  - "tools/explore.py run"'),
             "does the work it is there to check")
        case("the analyst role may record a review", lambda d: edit(d, "factory/agents/analyst/agent.md", '  - "tools/explore.py preliminary-result"', '  - "tools/explore.py preliminary-result"\n  - "tools/explore.py review"'),
             "only the review agent may call")
        case("the analyst role may make the hand-over", lambda d: edit(d, "factory/agents/analyst/agent.md", '  - "tools/explore.py preliminary-result"', '  - "tools/explore.py preliminary-result"\n  - "tools/explore.py hand-over"'),
             "only the coordinating agent may call")
        case("the analyst role may draft the paper, which is the writer's (0.54.0)", lambda d: edit(d, "factory/agents/analyst/agent.md", '  - "tools/sf.py notebook"', '  - "tools/sf.py notebook"\n  - "tools/sf.py paper-draft"'),
             "only the writer agent may call")
        case("the coordinating role may keep the manuscript log, which is the writer's (0.54.0)", lambda d: edit(d, "factory/agents/coordinating/agent.md", '  - "tools/sf.py close"', '  - "tools/sf.py close"\n  - "tools/sf.py manuscript"'),
             "only the writer agent may call")
        case("the writer drops what factory.yaml says it may not do (0.54.0)",
             lambda d: edit(d, "factory/agents/writer/agent.md", "rewrite a paragraph of the scientist's without asking\".", "\"."), "under `may_not`")
        case("a role names a command the tool does not have", lambda d: edit(d, "factory/agents/analyst/agent.md", '"tools/explore.py choice"', '"tools/explore.py decide"'),
             "has no command `decide`")
        case("a role names a skill that does not exist", lambda d: edit(d, "factory/agents/analyst/agent.md", '"skill:explore-a-record"', '"skill:explore-everything"'),
             "its SKILL.md does not exist")
        case("a role names a role that does not exist", lambda d: edit(d, "factory/agents/coordinating/agent.md", '"role:review"', '"role:auditing"'), "which is not a role")
        case("a role file loses a front matter key", lambda d: edit(d, "factory/agents/review/agent.md", "hands_on:", "gives:"), "front matter lacks hands_on")
        case("a stage's command is taken from the role factory.yaml gives it to",
             lambda d: edit(d, "factory/agents/analyst/agent.md", '  - "tools/sf.py test"\n', ""), "may not call `tools/sf.py test`")
        case("factory.yaml gives a stage to a role with no file",
             lambda d: edit(d, "factory/factory.yaml", "      done_by: [curating]", "      done_by: [librarian]"), "which has no role file")
        case("the review role's file stops naming the author's account as a place it must never see",
             lambda d: edit(d, "factory/agents/review/agent.md", '  - "path:record/analyst/*"\n', ""), "does not name the analyst's own account")
        case("the review role's file stops naming the author's account where it is kept as flat files",
             lambda d: edit(d, "factory/agents/review/agent.md", '  - "path:record/*analyst*"\n', ""), "(path:record/*analyst*)")
        case("the analyst role may name its own reviewer",
             lambda d: edit(d, "factory/agents/analyst/agent.md", '  - "tools/explore.py preliminary-result"', '  - "tools/explore.py preliminary-result"\n  - "tools/explore.py reviewer"'),
             "only the coordinating agent may call")
        case("the coordinating role can no longer name a reviewer",
             lambda d: edit(d, "factory/agents/coordinating/agent.md", '  - "tools/explore.py reviewer"\n', ""), "no exploratory study could reach one")
        case("a role loses its own place to write its account",
             lambda d: edit(d, "factory/agents/curating/agent.md", '  - "record/curating/*.md"\n', ""), "its own place for its account")
        case("a role may write in another role's place",
             lambda d: edit(d, "factory/agents/review/agent.md", '  - "record/review/*.md"', '  - "record/review/*.md"\n  - "record/analyst/*.md"'), "in the analyst role's place")
        case("the skill says to hold out in another order than the role file",
             lambda d: edit(d, "factory/agents/analyst/skills/explore-a-record/SKILL.md", "Read what is known before you hold anything out", "Hold data out before you read what is known"),
             "do not say the same thing under **The order.**")
        case("the role file and a skill disagree on when to call end",
             lambda d: edit(d, "factory/agents/analyst/skills/write-up-a-preliminary-result/SKILL.md", "do not call `end`: status names the review agent", "call `end`: status then names the review agent"),
             "do not say the same thing under **When to end.**")
        case("a skill lets an agent quote a number seen only in a person's notebook",
             lambda d: edit(d, "factory/agents/analyst/skills/write-up-a-preliminary-result/SKILL.md", "is quoted only once that notebook has run as an analysis and printed it",
                            "may be quoted as it was seen"), "do not say the same thing under **Notebooks.**")
        case("the role file drops the paragraph the skills must carry",
             lambda d: edit(d, "factory/agents/analyst/agent.md", "**When to end.** After", "After"), "no paragraph beginning **When to end.**")
        case("the review skill says another place to write than the role file",
             lambda d: edit(d, "factory/agents/review/skills/review-work/SKILL.md", "Your account for the coordinating agent goes in `record/review/`", "Your account goes beside the author's"),
             "do not say the same thing under **Where you write.**")
        case("the curating skill lets it start before the end",
             lambda d: edit(d, "factory/agents/curating/skills/draft-a-knowledge-page/SKILL.md", "Start on an exploratory study only when", "Start on an exploratory study whenever notes are open, even before"),
             "do not say the same thing under **When you start.**")
        case("the curating role may end an exploratory study", lambda d: edit(d, "factory/agents/curating/agent.md", '  - "tools/explore.py resolve"', '  - "tools/explore.py resolve"\n  - "tools/explore.py end"'),
             "only the analyst agent may call")
        case("a skill shows an agent's command without `--model`, which the tool would refuse",
             lambda d: edit(d, "factory/agents/analyst/skills/explore-a-record/SKILL.md", "known --exploration <x> --by <you> --model <your model>",
                            "known --exploration <x> --by <you>"), "has no `--model`")
        case("a skill shows a command with an option the tool does not have",
             lambda d: edit(d, "factory/agents/review/skills/review-work/SKILL.md", "--verdict block --file", "--verdict block --report"),
             "does not parse under the tool's options")
        case("a skill shows a command of a tool that does not have it",
             lambda d: edit(d, "factory/agents/analyst/skills/write-up-a-preliminary-result/SKILL.md", "uv run tools/explore.py status --exploration",
                            "uv run tools/explore.py where --exploration"), "does not parse under the tool's options")
        case("a role file names a command, without `uv run`, with an option its tool does not have",
             lambda d: edit(d, "factory/agents/coordinating/agent.md", "`sf.py status`", "`sf.py status --verbose`"), "is not an option of `sf.py status`")
        case("a description that is not one sentence", lambda d: edit(d, "factory/agents/review/agent.md", "records what it found.\"", "records what it found. It also fixes it.\""),
             "`description` is one sentence")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1
