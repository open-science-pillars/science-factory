# Part of tools/sf.py: the start, a plan's steps run fenced, the tests and rehearsals, the definition's stamp. Not a tool and not a module of its own: sf.py runs this file from its source
# text in its own globals at the place it stood (`_part("steps")`), so every name here is the tool's and the tool's are its.

# ---- commands -----------------------------------------------------------
def cmd_start(study: Study, a) -> None:
    if study.log.exists():
        raise Refused("this study is already started")
    if not str(a.question).strip().endswith("?"):
        raise Refused("the question is not a question: `--question` is one sentence ending in a question mark")
    asked_by = getattr(a, "asked_by", None)
    if asked_by and (not ACTOR.fullmatch(asked_by) or not asked_by.startswith("human:") or asked_by.lower() in PLACEHOLDER_ACTORS):
        raise Refused("`--asked-by` names the person who asked, as human:<id>")
    data = {"id": a.id, "question": a.question}
    request = getattr(a, "request", None)
    src = Path(request).resolve() if request else None
    if src is not None and not src.is_file():
        raise Refused(f"the request file {request} does not exist")
    release = release_at_start(study, a, src)
    study.d.mkdir(parents=True, exist_ok=True)
    if src is not None:
        if src.is_relative_to(study.d):
            dest = src
        else:
            dest = study.d / "request.md"  # the request the study answers is kept inside the study
            if dest.exists() and sha_file(dest) != sha_file(src):
                raise Refused("the study already holds a different request.md; start with `--request` on that file, or remove it")
            shutil.copyfile(src, dest)
        data["request"] = {"file": dest.relative_to(study.d).as_posix(), "sha": sha_file(dest)}
        figs = exploration_figures_beside(src)
        if figs:  # a request from an exploration's hand-over brings the exploration's figures, bound here by checksum
            (study.d / "exploration-figures").mkdir(exist_ok=True)
            for f in figs:
                shutil.copyfile(src.parent / f["file"], study.d / "exploration-figures" / Path(f["file"]).name)
            data["exploration_figures"] = [{**f, "file": f"exploration-figures/{Path(f['file']).name}"} for f in figs]
        if (src.parent / "hand-over.json").is_file() and (src.parent.parent / "exploration-log.jsonl").is_file():
            with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
                ho = json.loads((src.parent / "hand-over.json").read_text())
                data["from_exploration"] = {"id": ho.get("from"), "path_from_study": os.path.relpath(src.parent.parent, study.d)}
    if asked_by:
        data["asked_by"] = asked_by
    if release:
        data["release"] = release
    for sub in ("receipts", "notes", "verdicts", "data"):
        (study.d / sub).mkdir(exist_ok=True)
    study.append(a.by, "study.started", data)
    print(f"started {a.id}" + (f" (request {data['request']['file']}, sha256 {data['request']['sha'][:12]})" if src else "")
          + (f". The {release_in_words(release)}; taken from {release['from']}" if release else ""))


def exploration_figures_beside(request: Path) -> list:
    """The figures an exploration's hand-over put beside the request (hand-over/figures.json), each checked against
    its checksum: [{file (from the hand-over folder), sha256, look, caption}]. Empty when the request is not a hand-over."""
    listing = Path(request).parent / "figures.json"
    if Path(request).name != "request.md" or not listing.is_file() or not (Path(request).parent / "hand-over.json").is_file():
        return []
    try:
        figs = json.loads(listing.read_text())["figures"]
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused("the hand-over's figures.json cannot be read; hand the exploration over again")
    for f in figs:
        if not re.fullmatch(r"figures/[A-Za-z0-9][A-Za-z0-9_.-]*", str(f.get("file"))) or sha_file(Path(request).parent / f["file"]) != f.get("sha256"):
            raise Refused(f"the hand-over's figure {f.get('file')} is not the picture the exploration kept (its checksum differs); hand it over again")
    return figs


def figures_for_the_lock(study: Study, plan: dict, ev: list, bound_events: list) -> list:
    """Every figure the people locking are asked to look at: the exploration's (bound at the start), then each test's and
    rehearsal's from the run the lock binds. Each {file, sha256, caption, by}; a picture changed since it was kept is refused."""
    out = []
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    for f in (start["data"].get("exploration_figures") or []) if start else []:
        out.append({"file": f["file"], "sha256": f["sha256"], "caption": f["caption"], "by": f"the exploration's {f['look']}"})
    for e in bound_events:
        who = TEST_NAMES.get(e["data"].get("test"), "") or f"the rehearsal {e['data'].get('id')}"
        for f in e["data"].get("figures") or []:
            out.append({"file": f["file"], "sha256": f["sha256"], "caption": f["shows"], "by": who})
    for f in out:
        if sha_file(study.d / f["file"]) != f["sha256"]:
            raise Refused(f"the figure {f['file']} is not the picture that was kept when it was drawn (its checksum differs): a person "
                          "is shown what the step drew, so run the step again")
    return out


def figures_in_words(figs: list, up: str = "../") -> list:
    """The figures as Markdown a pull request shows: each picture, with its caption from the step that drew it."""
    if not figs:
        return ["No figure was drawn: neither the exploration's looks nor the plan's steps kept one. A number can agree with a claim "
                "that a picture would show to be wrong; ask for a figure if one would help.", ""]
    out = [f"Look at each figure yourself before you approve. Do not take the captions, or anyone's \"good agreement\", for it: "
           f"{len(figs)} figure(s), each bound by checksum in the manifest.", ""]
    for i, f in enumerate(figs, 1):
        if str(f["file"]).endswith(".html"):  # a notebook's exported page: an interactive figure, opened in a browser
            out += [f"[Open the notebook page: {f['caption']}]({up}{f['file']})", "",
                    f"*Figure {i}, an interactive notebook page exported by {f['by']} (sha256 {f['sha256'][:12]}): {f['caption']}. Download it "
                    "and open it in a browser (GitHub shows its source); it loads marimo's page code from a public site, and the outputs are "
                    "inside the file. It is a second run of the notebook, as marimo draws its page: it may show what the look never printed, "
                    "so nothing on it is quotable.*", ""]
            continue
        out += [f"![{f['caption']}]({up}{f['file']})", "", f"*Figure {i}, drawn by {f['by']} (sha256 {f['sha256'][:12]}): {f['caption']}*", ""]
    return out


def request_of(ev: list) -> dict | None:
    start = next((e for e in ev if e["kind"] == "study.started"), None)
    return start["data"].get("request") if start else None


def checked_plan(study: Study) -> dict:
    plan = study.plan()
    problems = check_plan(plan, study)
    if problems:
        raise Refused("the analysis plan does not pass its check: " + "; ".join(problems))
    return plan


def cmd_check_plan(study: Study, a) -> None:
    problems = check_plan(study.plan(), study)
    for x in problems:
        print("plan check:", x)
    if problems:
        raise Refused(f"{len(problems)} problem(s) in the analysis plan")
    note_held_out(study, study.plan(), study.events())  # in a started study: what is held out goes on record, or a change is refused
    print("plan check: the analysis plan is complete")


def passed_names(passes=()) -> list:
    """The names of the variables a command is given: the short list and every UV_ variable, where the caller
    has them set, and the names its plan step lists. The three PYTHON settings are added when it runs."""
    names = {k for k in os.environ if k in PASSED_ON or k.startswith("UV_")}
    names |= {k for k in passes or () if k in os.environ}
    return sorted(n for n in names if not n.upper().startswith(("PYTHON", "SF_")))


def given_names(passes=()) -> list:
    """The names of the variables a command of a plan runs under: the fixed list the tool builds for every script
    (tools/fence.py, `minimal_environment`) and the names its plan step lists. Nothing else of the caller's arrives."""
    built = fence.minimal_environment(Path("/"), sys.executable, mark=("SF_INSIDE_A_STEP", "1"))
    return sorted({*built, *(k for k in passes or () if k in os.environ and not k.upper().startswith(("PYTHON", "SF_")))})


def not_set(step: dict) -> list:
    return [n for n in step.get("passes_environment") or [] if n not in os.environ]


NOT_COPIED = ("study-log.jsonl", "scorecard.json", "curation-list.json")  # what a command of a plan is never shown
NOT_COPIED_FOLDERS = ("notes", "verdicts", ".git", "__pycache__")
RUNS = []  # how each command of this process ran, newest last: what the event of its test, rehearsal or opening records


def how_it_ran(since: int = 0) -> dict:
    """What the log records about how the commands of one step ran: whether the kernel fence was applied and
    tried for each, what a command could read and write, and anything it left running."""
    runs = RUNS[since:]
    if not runs:
        return {"commands": 0}
    worst = fence.KERNEL if all(r["confined"] == fence.KERNEL for r in runs) else fence.SCRATCH_ONLY
    return {"commands": len(runs), "confined": worst, "interpreter": runs[-1].get("interpreter"),
            "fence": runs[-1].get("fence"), "processes_ended": sum(r.get("ended", 0) for r in runs),
            "launcher_settings": runs[-1].get("settings") or {}, "interpreter_file": runs[-1].get("interpreter_file")}


def step_reach(study: Study, plan: dict) -> tuple:
    """What a command of the plan may read outside its scratch copy of the study (A7-02): (each file the lock binds outside the
    study, by its real path, and a promoted method's record and known-answer cases beside a bound script, each by the checksum
    the record keeps and the validator checks; each folder of a bound Python file, which it may list and not read, so that
    Python can find the bound modules beside it; why not, a list of sentences). A bound file in the tools' folder, or a listed folder that is that
    folder or lies in it, is a reason not to run: a step never reads the tools."""
    files, folders, why, of_tools = [], [], [], []
    tools = TOOL.parent.resolve()
    for key in study.code_hashes(plan):  # what the lock binds is what the command may read, file by file
        if key.startswith("("):
            continue
        f = study.word(key, plan).resolve()
        if f.is_relative_to(study.d.resolve()) or not f.is_file():
            continue
        if f.is_relative_to(tools):
            of_tools.append(key)
            continue
        files.append(str(f))
        if f.suffix in IMPORTABLE:
            folders.append(str(f.parent))
    for d in sorted(set(folders)):  # a promoted method's own record and cases, which its known-answer tests read (row 1.29)
        rec = Path(d) / "method.json"
        if not rec.is_file() or rec.is_symlink():
            continue
        try:
            m = json.loads(rec.read_text())
        except (OSError, ValueError):
            continue
        named = [rec] + [Path(d) / str((m.get(k) or {}).get("file")) for k in ("readme",) if isinstance(m.get(k), dict)]
        for case, kept in (m.get("cases") or {}).items() if isinstance(m.get("cases"), dict) else []:
            named += [Path(d) / "known-answers" / str(case) / str(rel) for rel in (kept if isinstance(kept, dict) else {})]
        for q in named:
            if q.is_file() and not q.is_symlink() and q.resolve().is_relative_to(Path(d).resolve()):
                files.append(str(q.resolve()))
    if of_tools:
        why.append(f"the plan names {len(of_tools)} file(s) of the tools ({', '.join(sorted(of_tools)[:3])}"
                   + (", and more" if len(of_tools) > 3 else "") + "), a file of the tools or one beside a tool it names: a plan's step "
                   "is never given the tools")
    for d in sorted(set(folders)):
        if Path(d).is_relative_to(tools) or tools.is_relative_to(Path(d)):
            why.append(f"`{d}`, the folder of a bound Python file, is, holds or lies in the tools' folder: a plan's step is never given "
                       "the tools; keep the plan's code in a folder of its own")
    return sorted(set(files)), sorted(set(folders)), why


def tools_named_problems(study: Study, plan: dict) -> list:
    """The plan check's word on a command that names the tools (A7-02): a plan's step is never given them."""
    return [f"`code`: {w}; name the plan's own code, in the study or in a method's folder" for w in step_reach(study, plan)[2]]


def step_window_problems(study: Study, plan: dict) -> list:
    """Why a test or a rehearsal on working data may not run (A7-02): a file the lock binds outside the study, other than Python
    code, holds a date inside the plan's held-out window, read as the fence reads a file a look is given. A step, like a look, is
    given no file of its own held-out window. (The files of the study itself are the study's, bound by the lock and shown in
    its request; they are not read here.)"""
    held = (plan.get("data") or {}).get("held_out") or {}
    windows = [w for w in [held.get("window"), *[(t or {}).get("window") for t in (plan.get("tests") or {}).values() if isinstance(t, dict)]]
               if isinstance(w, dict) and w.get("start") and w.get("end")]
    if not windows:
        return []
    ex = explore_tool()
    sa = {"window": {"start": str(windows[0]["start"]), "end": str(windows[0]["end"])},
          "also_set_aside": [{"start": str(w["start"]), "end": str(w["end"])} for w in windows[1:]]}
    out = []
    files, _folders, _why = step_reach(study, plan)
    for f in files:
        if Path(f).suffix in IMPORTABLE:
            continue
        try:
            found = ex.file_problems(Path(f), sa, f, written=True)
        except Exception as e:  # noqa: BLE001  a file the fence cannot read is not given
            found = [f"`{f}` could not be read by the fence ({type(e).__name__})"]
        out += [q.replace("set-aside window", "plan's held-out window") for q in found]
    return out


def run_argv(study: Study, plan: dict, argv: list, passes=(), network: bool = False) -> int:
    """Run one command of the plan the way a look is run (tools/fence.py): in a scratch copy of the study, with an
    interpreter prepared beforehand, an environment the tool builds (a fixed short list and the names the plan
    step lists under `passes_environment`), the kernel fence where the machine has one, and nothing left running
    afterwards. The command can read its scratch copy, each file the lock binds outside the study (file by file: the
    folder of a bound Python file it may list, not read, A7-02) and the system's folders; it can write its scratch copy.
    It is never shown the study log, the notes or the verdicts, and it cannot read the tools: a plan naming a file of
    the tools fails its check and is not run. What it wrote is brought back into the study afterwards, except a change
    to a file the tool keeps, which fails the run. There is no input to read. `network`: whether it may reach the network where
    the kernel fence can deny it (Seatbelt); the opening's fetch alone asks for it."""
    try:
        launcher, script = launch(argv)
        if launcher is None:
            return 126
        at = [str(w) for w in argv].index(script, 1)
        scratch = fence.make_scratch("sf-step-")
    except (ValueError, OSError):
        return 127
    work = scratch / "work" / "study"
    try:
        shutil.copytree(study.d, work, symlinks=True,
                        ignore=lambda folder, names: [n for n in names if (Path(folder) == study.d and (n in NOT_COPIED or n in NOT_COPIED_FOLDERS))
                                                      or n == "__pycache__"])
        before = {}
        for base, dirs, files in os.walk(work):
            for name in files + [d for d in dirs if (Path(base) / d).is_symlink()]:
                q = Path(base) / name
                before[q.relative_to(work).as_posix()] = os.readlink(q) if q.is_symlink() else sha_file(q)
        try:
            ready = fence.Prepared([str(w) for w in argv[:at]], study.word(script, plan), scratch, pin=scripts_pin(), untrusted=[study.d, work],
                                   mark=("SF_INSIDE_A_STEP", study.d.name), passes={k: os.environ[k] for k in passes or () if k in os.environ
                                                                                    and not k.upper().startswith(("PYTHON", "SF_"))})
        except fence.Cannot as why:
            print(f"this command was not run: {why}", file=sys.stderr)
            return 127
        seed = study_seed(study.events()) if any("{seed}" in str(w) for w in argv) else None
        if seed is None and any("{seed}" in str(w) for w in argv):
            print("this command was not run: it passes `{seed}`, and the study has no seed yet. The tool draws it at the first run "
                  "of the known-answer tests; run them first", file=sys.stderr)
            return 127
        words = [study.expand(t, plan, study_dir=work, seed=seed) for t in argv[at:]]
        bound, listed, why_not = step_reach(study, plan)
        if why_not:
            print("this command was not run: " + "; ".join(why_not[:3]), file=sys.stderr)
            return 127
        read = [*ready.read, *bound]
        never = [str(p) for p in (study.log, TOOL, TOOL.parent) if not any(Path(p).resolve().is_relative_to(Path(r).resolve()) for r in read)]
        try:
            ran = ready.run(words, work, also_read=bound, also_list=listed, never_read=never, never_write=[str(study.d)], inherit=True,
                            network=network)
        except fence.Cannot as why:
            print(f"this command was not run: {why}", file=sys.stderr)
            return 127
        code = ran["code"]
        RUNS.append({"confined": ran["confined"], "fence": ran["fence"], "ended": ran["ended"], "interpreter": ready.how,
                     "settings": ready.settings, "interpreter_file": ready.interpreter})
        wrong = fence.judged(ran, "this command", shown=4)
        if wrong["not_run"] is not None:
            print("this command was not run: this machine has a kernel fence and it could not be put up or did not hold ("
                  + wrong["not_run"] + ")", file=sys.stderr)
            return code or 120
        if wrong["left_alive"]:
            print(wrong["left_alive"] + "; the run is a failure", file=sys.stderr)
            code = code or 97
        if wrong["tools_changed"]:
            print(wrong["tools_changed"] + "; the run is a failure", file=sys.stderr)
            code = code or 98
        kept = []
        after = set()
        for base, dirs, files in os.walk(work):
            dirs.sort()
            for name in sorted(files) + [d for d in dirs if (Path(base) / d).is_symlink()]:
                q = Path(base) / name
                rel = q.relative_to(work).as_posix()
                after.add(rel)
                now = os.readlink(q) if q.is_symlink() else sha_file(q)
                if before.get(rel) == now:
                    continue
                if rel in PROTECTED or rel.split("/")[0] in PROTECTED_FOLDERS + ACT_FOLDERS:
                    kept.append(rel)
                    continue
                dest = study.d / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.is_symlink() or dest.is_file():
                    dest.unlink()
                if q.is_symlink():
                    os.symlink(now, dest)
                else:
                    shutil.copyfile(q, dest)
        for rel in sorted(set(before) - after):  # what the command removed is removed, unless the tool keeps it
            if rel in PROTECTED or rel.split("/")[0] in PROTECTED_FOLDERS + ACT_FOLDERS:
                kept.append(rel)
            else:
                with contextlib.suppress(OSError):
                    (study.d / rel).unlink()
        if kept:
            print("this command changed files the tool keeps (" + ", ".join(kept[:5]) + "); they were left as they stood and the "
                  "run is a failure", file=sys.stderr)
            code = code or 94
        return code
    except OSError as failure:
        print(f"this command was not run: {failure}", file=sys.stderr)
        return 127
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def runnable(study: Study, plan: dict, argv: list) -> bool:
    first = study.expand(argv[0], plan)
    return bool(shutil.which(first) or (study.d / first).is_file())


def early_data(study: Study, plan: dict, ev: list) -> list:
    """Held-out data sitting in the study before its opening: every held-out test's own data path is watched."""
    out = []
    for t in HELD_OUT_TESTS:
        spec = plan["tests"].get(t)
        if spec and not any(e["kind"] == "opening.started" and e["data"]["test"] == t for e in ev):
            rel = spec.get("data") or plan["data"]["held_out"]["path"]
            if study.path(rel).exists():
                out.append(rel)
    return out


def figures_declared(step) -> list:
    """The figures a test or a rehearsal declares, as {file, shows}: what a person will be asked to look at."""
    figs = step.get("figures") if isinstance(step, dict) else None
    return [f for f in figs if isinstance(f, dict) and is_text(f.get("file"))] if isinstance(figs, list) else []


def figures_problems(where: str, step: dict) -> list:
    if "figures" not in step:
        return []
    figs = step["figures"]
    if not isinstance(figs, list) or not figs:
        return [f"`{where}.figures`: a list of {{file: figures/name.svg, shows: what the picture shows, in words}}"]
    p = []
    for f in figs:
        if not isinstance(f, dict) or set(f) != {"file", "shows"} or not is_text(f.get("file")) or len(str(f.get("shows") or "").split()) < 3:
            p.append(f"`{where}.figures`: each entry is {{file: figures/name.svg, shows: what the picture shows, in words}}")
        elif Path(str(f["file"])).suffix.lower() not in PICTURES:
            p.append(f"`{where}.figures`: `{f['file']}` is not a picture a person can look at ({', '.join(PICTURES)})")
    return p


def figures_drawn(study: Study, step: dict) -> tuple:
    """(the declared figures that exist, each {file, sha256, shows}; the declared figures that do not)."""
    have, missing = [], []
    for f in figures_declared(step):
        sha = sha_file(study.path(f["file"]))
        (have.append({"file": f["file"], "sha256": sha, "shows": " ".join(str(f["shows"]).split())}) if sha else missing.append(f["file"]))
    return have, missing


def clear_outputs(study: Study, step: dict) -> Path | None:
    """Remove what a step is about to write, so a pass is a receipt this run wrote and nothing left behind
    can steer it."""
    rp = study.path(step["receipt"]) if step.get("receipt") else None
    for f in ([rp] if rp else []) + [study.path(w) for w in step.get("writes") or []] + [study.path(g["file"]) for g in figures_declared(step)]:
        if f.is_file() or f.is_symlink():
            f.unlink()
    return rp


def run_step(study: Study, plan: dict, argvs: list, passes=()) -> tuple:
    """Run the commands of one test or rehearsal, then look at what they did to the code identity:
    (exit code, what went wrong or None, the identity afterwards). A step that leaves behind a file its own
    command names, without the plan declaring it under `writes`, would change the identity every later step is
    held to; so would a step that rewrites something it is tested on. Either fails the run, in words."""
    before = study.code_hashes(plan)
    code = 0
    for argv in argvs:
        code = run_argv(study, plan, argv, passes)
        if code != 0:
            break
    after = study.code_hashes(plan)
    problem = None
    if code == 0:
        new = sorted(k for k in after if k not in before)
        changed = sorted(k for k in before if after.get(k) != before[k])
        if new:
            code, problem = 94, ("this run wrote files that its own command names and the plan does not declare ("
                                 + ", ".join(new) + "): list them under `writes` for this step, and the tool will remove "
                                 "them before each run and keep them out of the locked code")
        elif changed:
            code, problem = 94, ("this run changed files that are locked with the code (" + ", ".join(changed)
                                 + "): a step does not write to what it is tested on")
    return code, problem, after


def cmd_test(study: Study, a) -> None:
    if a.what not in FREE_TESTS:
        raise Refused(f"`{a.what}` is not a test that runs before the lock (known-answers or working-data); "
                      "held-out data is run only by `open-held-out`")
    plan = checked_plan(study)
    if early_data(study, plan, study.events()):
        raise Refused("held-out data is present in the workspace before any opening; testing stops here")
    note_held_out(study, plan, study.events())
    refuse_unrecorded_criteria(plan, study.events(), "Nothing was run")
    fenced = release_step_problems(study, plan, study.events())
    if fenced:
        raise Refused("under the release set aside, this test is refused: " + "; ".join(fenced[:4]) + ". A step is given no file past the "
                      "cut-off, as a look is not. Nothing was run")
    inside = step_window_problems(study, plan)
    if inside:
        raise Refused("this test is refused: " + "; ".join(inside[:4]) + ". A step on working data is given no file of the plan's own "
                      "held-out window, as a look is given none of its set-aside window (A7-02). Nothing was run")
    spec = plan["tests"][a.what]
    untested = promoted_untested(study, plan)
    if untested:
        raise Refused("the plan uses promoted methods whose own known-answer tests have not passed in this study on this plan and code: "
                      + ", ".join(untested) + ". Nothing was run")
    if not_set(spec):
        raise Refused(f"the plan passes {', '.join(not_set(spec))} to this test (`passes_environment`) and it is not set in "
                      "the environment; set it and run again. Nothing was run")
    passes = spec.get("passes_environment") or ()
    if a.what == "known-answers" and criteria_fixed_event(study.events()) is None:  # fixed before the simulation first runs
        study.append(a.by, "criteria.fixed", {"criteria": criteria_now(plan), "how": "recorded by the study tool at the first run of the "
                                              "known-answer tests, before it ran; a later change is recorded with `sf.py criteria-change`"})
    seed = study_seed(study.events())
    if a.what == "known-answers" and seed is None:  # drawn once, before the first run, and never again for this study
        given = os.environ.get("SF_GIVEN_SEED", "").strip()  # for a worked example that must give the same result on every run
        if given:
            if not (given.isdigit() and len(given) == 10 and given[0] != "0"):
                raise Refused("SF_GIVEN_SEED is a seed of ten digits, not starting with 0; unset it to have the tool draw one")
            seed = int(given)
            study.append(a.by, "seed.drawn", {"seed": seed, "given": True, "how": "given by the environment (SF_GIVEN_SEED), not drawn: "
                                              "chosen by whoever ran the tests, so it is said at the top of the lock request"})
        else:
            seed = secrets.randbelow(9 * 10 ** 9) + 10 ** 9  # ten digits: never read as a date by the fence
            study.append(a.by, "seed.drawn", {"seed": seed, "how": "drawn by the study tool from the operating system's entropy, once, "
                                              "at the first run of the known-answer tests; every later run is given the same seed"})
    rp = clear_outputs(study, spec)  # a pass is a receipt this run wrote, never one left behind
    mark = len(RUNS)
    code, problem, identity = run_step(study, plan, [spec["command"]], passes)
    if code == 0 and not rp.is_file():
        code = 96  # exit 0 and no receipt is not a pass
    drawn, undrawn = figures_drawn(study, spec)
    if code == 0 and undrawn:
        code, problem = 94, "the plan declares figures this test did not draw: " + ", ".join(undrawn)
    rates = None
    if a.what == "known-answers" and code == 0:
        code, problem, rates = same_rates_again(study, plan, spec, rp, seed, identity)
    study.append(a.by, "test.run", {"test": a.what, "exit": code, "plan_sha": study.plan_sha(), "figures": drawn,
                                    "code": identity, "receipt_sha": sha_file(rp), "problem": problem,
                                    "env": env_stamp(study, plan), "env_names": given_names(passes),
                                    "held_out_sha": held_out_block(plan)["sha"], "ran_in": how_it_ran(mark),
                                    **({"seed": seed, "rates": rates} if a.what == "known-answers" else {})})
    name = TEST_NAMES.get(a.what, a.what)
    missed = criteria_missed(plan, rp) if a.what == "known-answers" and code == 0 else []
    if missed:  # the step ran, and the plan cannot be registered on what it measured: never print "pass" for that (0.48.1)
        print(f"{name}: ran (exit {code}), and the simulation check does not meet the plan's criteria: " + "; ".join(missed)
              + ". Registering the plan will be refused; the ways on are an estimate registered in advance, more data, or stop")
        return
    print(f"{name}: {'pass' if code == 0 else 'FAIL'} (exit {code})" + (f"; {problem}" if problem else ""))
    if code != 0:
        raise Refused(f"{name} did not pass" + (f": {problem}" if problem else ""))


def criteria_missed(plan: dict, receipt: Path) -> list:
    """Each rule or estimate whose criteria the known-answers receipt does not meet, with the rates it missed in words, as the lock
    will judge them (`cannot_decide`); empty when every one is met or the receipt cannot be read for it (the lock then says why)."""
    try:
        known = json.loads(Path(receipt).read_text())
    except (OSError, ValueError):
        return []
    out = []
    for r in items_of(plan):
        pe = evidence_of(r)
        try:
            block = dig(known, pe["path"])
        except (KeyError, TypeError):
            continue
        if not isinstance(block, dict) or holds(pe.get("require") or [], block):
            continue
        rates = [common.rate_in_words(c["field"], block.get(c["field"]), c["op"], c["value"]) for c in pe["require"] if not holds([c], block)]
        out.append(f"{'estimate' if is_estimate(plan) else 'rule'} {r.get('id')}: " + ", ".join(rates))
    return out


def cmd_criteria_change(study: Study, a) -> None:
    """A change to a plan's criteria after the known-answer tests first ran, recorded with its reason: a person's decision, never
    a move to what the simulation measured. The plan on disk already carries the new values (a person edits the plan)."""
    plan = checked_plan(study)
    ev = study.events()
    study.check_actor(a.by)
    if criteria_fixed_event(ev) is None:
        raise Refused("nothing is fixed yet: a plan's criteria are fixed at the first run of its known-answer tests, and until then the "
                      "plan sets them freely")
    if any(e["kind"] == "opening.started" for e in ev):
        raise Refused("held-out data has been opened in this study; its criteria are not changed afterwards")
    if a.by.casefold() in ran_tests(ev):
        raise Refused(f"{a.by} ran this study's tests or rehearsals; a change to the criteria is recorded by the coordinating step or a "
                      "person, not by whoever builds the method")
    told_by = " ".join(str(getattr(a, "told_by", None) or "").split())
    if a.by.startswith("agent:") and not told_by:
        raise Refused("an agent records a change to the criteria only as a person's word: name the person who asked for it with "
                      "`--told-by` and give their reason, in their words, with `--reason`")
    reason = " ".join(str(a.reason or "").split())
    if len(reason.split()) < 5:
        raise Refused("`--reason` says, in a sentence of five words or more, why the criteria changed after the known-answer tests ran; "
                      "the lock request shows it at its top and the finding shows it beside the factory's usual values")
    diffs = criteria_differences(plan, ev)
    if not diffs:
        raise Refused("nothing to record: the plan's criteria are the ones in force (fixed at the first run of the known-answer tests, "
                      "with every recorded change)")
    study.append(a.by, "criteria.changed", {"from": criteria_in_force(ev), "to": criteria_now(plan), "changes": diffs, "reason": reason,
                                            "told_by": told_by or None})
    print("criteria changed, on the record: " + "; ".join(f"{d['item']}: {d['field']} was {d['was']}, is {d['now']} (usual {d['usual']})"
                                                          for d in diffs) + ". The lock request shows it at its top, and the finding beside "
          "the factory's usual values. The tests run again on the plan as it is now")


def study_seed(ev: list) -> int | None:
    """The study's seed: drawn once, at the first run of its known-answer tests (`seed.drawn`), or None before that."""
    e = next((e for e in ev if e["kind"] == "seed.drawn"), None)
    return e["data"]["seed"] if e else None


def rates_of(plan: dict, known: dict) -> dict:
    """What the known-answer tests measured for each rule or estimate, at its evidence path, without what they echo."""
    out = {}
    for r in items_of(plan):
        with contextlib.suppress(KeyError, TypeError):
            block = dig(known, evidence_of(r)["path"])
            out[r["id"]] = {k: v for k, v in block.items() if k not in ("tested_rule", "tested_estimate")} if isinstance(block, dict) else block
    return out


def same_rates_again(study: Study, plan: dict, spec: dict, rp: Path, seed, identity: dict) -> tuple:
    """(exit, problem, rates) for a known-answer run that exited 0: its receipt records the seed it was given, when its command
    passes `{seed}`, and its rates are those of an earlier passing run on the same plan, code and seed, when there was one."""
    try:
        known = json.loads(rp.read_text())
    except (OSError, ValueError):
        return 95, "the known-answers receipt is not JSON", None
    if any("{seed}" in str(w) for w in spec["command"]) and str((known if isinstance(known, dict) else {}).get("seed")) != str(seed):
        return 92, (f"the receipt does not record the seed it was given ({seed}) as `seed`: a receipt records its seed, so that anyone "
                    "can run the simulation again and get the same rates"), None
    rates = rates_of(plan, known if isinstance(known, dict) else {})
    psha = study.plan_sha()
    for e in reversed(study.events()):
        d = e["data"]
        if (e["kind"] == "test.run" and d.get("test") == "known-answers" and d.get("exit") == 0 and d.get("seed") == seed
                and d.get("plan_sha") == psha and d.get("code") == identity and d.get("rates") is not None):
            if d["rates"] != rates:
                return 93, (f"the same code, plan and seed gave other rates than the run at log event {e['seq']} (then "
                            f"{json.dumps(d['rates'], sort_keys=True)[:300]}; now {json.dumps(rates, sort_keys=True)[:300]}): the tests draw "
                            "randomness that the seed does not fix. Find it (the plan check names what it can read) and draw from the "
                            "seed"), rates
            break
    return 0, None, rates


def rule_fields(plan: dict) -> list:
    """(id, field) for every receipt field a rule reads, or, for an estimate, the estimate and the two ends of its interval."""
    out = []
    h = headline_of(plan)
    if h and all(is_text(h[k]) for k in ("estimate", "low", "high")):  # the headline's fields, read like a rule's: every receipt carries them
        out += [("headline", h["estimate"]), ("headline", h["low"]), ("headline", h["high"])]
    if is_estimate(plan):
        for e in items_of(plan):
            out += [(e["id"], e["estimate"]), (e["id"], e["interval"]["low"]), (e["id"], e["interval"]["high"])]
        return list(dict.fromkeys(out))
    for r in plan["rules"]:
        for c in list(r["supported_if"]) + [c for g in r["refuted_if"] for c in g]:
            out.append((r["id"], c["field"]))
    return out


def unresolved(plan: dict, receipt) -> list:
    """Rule fields a receipt does not carry as finite numbers."""
    bad = []
    for rid, field in rule_fields(plan):
        try:
            ok = is_num(dig(receipt, field))
        except (KeyError, TypeError):
            ok = False
        if not ok:
            bad.append(f"{rid}: {field}")
    return bad


def cmd_rehearse(study: Study, a) -> None:
    """A rehearsal on working data of something the opening depends on
    (its fetch path, the form of the finding), so the one opening is not
    spent discovering that it never worked."""
    plan = checked_plan(study)
    reh = next((r for r in plan.get("rehearsals") or [] if r["id"] == a.id), None)
    if not reh:
        raise Refused(f"no rehearsal `{a.id}` is in the plan")
    untested = promoted_untested(study, plan, but=a.id)
    if untested:
        raise Refused("the plan uses promoted methods whose own known-answer tests have not passed in this study on this plan and code: "
                      + ", ".join(untested) + ". Nothing was run")
    if early_data(study, plan, study.events()):
        raise Refused("held-out data is present in the workspace before any opening; testing stops here")
    note_held_out(study, plan, study.events())
    fenced = release_step_problems(study, plan, study.events())
    if fenced:
        raise Refused("under the release set aside, this rehearsal is refused: " + "; ".join(fenced[:4]) + ". A step is given no file past "
                      "the cut-off, as a look is not. Nothing was run")
    inside = step_window_problems(study, plan)
    if inside:
        raise Refused("this rehearsal is refused: " + "; ".join(inside[:4]) + ". A step on working data is given no file of the plan's own "
                      "held-out window, as a look is given none of its set-aside window (A7-02). Nothing was run")
    if not_set(reh):
        raise Refused(f"the plan passes {', '.join(not_set(reh))} to this rehearsal (`passes_environment`) and it is not set "
                      "in the environment; set it and run again. Nothing was run")
    passes = reh.get("passes_environment") or ()
    rp = clear_outputs(study, reh)
    data_before = committable_data(study)  # definition 0.49.1: a data file this dry run writes where git would commit it is said now
    mark = len(RUNS)
    absent = [str(n) for n in reh.get("needs") or [] if not study.word(n, plan).is_file()]
    if absent:  # what the rehearsal needs is not there: nothing is run, and the attempt is logged as a failure
        code, problem, identity = 93, "the rehearsal needs these files and they do not exist: " + ", ".join(absent), study.code_hashes(plan)
    else:
        code, problem, identity = run_step(study, plan, reh["steps"], passes)
    if code == 0 and rp is not None:
        try:
            missing = unresolved(plan, json.loads(rp.read_text()))
        except (OSError, ValueError):
            missing = ["no readable receipt"]
        if missing:
            code, problem = 95, "the rehearsal receipt lacks rule fields: " + ", ".join(missing)
    drawn, undrawn = figures_drawn(study, reh)
    if code == 0 and undrawn:
        code, problem = 94, "the plan declares figures this rehearsal did not draw: " + ", ".join(undrawn)
    wrote = data_written_problem(study, data_before) if code == 0 else None
    if wrote:
        code, problem = 96, wrote
    study.append(a.by, "rehearsal.run", {"id": a.id, "exit": code, "plan_sha": study.plan_sha(), "figures": drawn,
                                         "code": identity, "receipt_sha": sha_file(rp) if rp else None,
                                         "problem": problem, "env": env_stamp(study, plan),
                                         "env_names": given_names(passes),
                                         "held_out_sha": held_out_block(plan)["sha"], "ran_in": how_it_ran(mark)})
    print(f"rehearsal {a.id}: {'pass' if code == 0 else 'FAIL'} (exit {code})" + (f"; {problem}" if problem else ""))
    if code != 0:
        raise Refused(f"rehearsal {a.id} did not pass")


def need_person(a, what: str) -> None:
    if not str(a.by).startswith("human:"):
        raise Refused(f"{what} is a person's act; the actor must be human:<id>")
    if str(a.by).lower() in PLACEHOLDER_ACTORS:
        raise Refused(f"`{a.by}` is the placeholder from the documents; give the person's own id, such as human:jdoe")
    if not evidence_ok(a.evidence):
        raise Refused(f"{what} needs --evidence: the https URL of the person's approving review or comment, host name "
                      "and all (https://.../pull/N is a placeholder), because an actor name typed at a prompt proves nothing")


def definition_tool():
    """The validator, loaded from beside this file by its path: it knows how a definition tree is read and
    what its checksum is, so the lock, `status` and the scorecard name a definition the same way it does."""
    if "check_factory" not in sys.modules:
        import importlib.util
        spec = _source_spec("check_factory", TOOL.parent / "check_factory.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["check_factory"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["check_factory"]


def definition_of(root: Path) -> dict:
    """The root file of a definition tree, read. Refuses a folder that holds none, and a schema this tool does not know."""
    fy = Path(root) / "factory.yaml"
    try:
        spec = yaml.safe_load(fy.read_text())
    except (OSError, yaml.YAMLError):
        spec = None
    if not isinstance(spec, dict) or not isinstance(spec.get("procedure"), dict):
        raise Refused(f"{root} is not a factory's definition: it has no factory.yaml with a `procedure` (the definition is a folder "
                      "rooted at factory.yaml; `tools/check_factory.py` says what is wrong with one)")
    if spec.get("schemaVersion") not in definition_tool().SCHEMAS:
        raise Refused(f"the definition at {root} says schema version `{spec.get('schemaVersion')}`, which this study tool does not know")
    return spec


def scripts_pin(root: Path | None = None) -> dict:
    """What every script the tools run is started with, as the definition pins it (factory.yaml, `scripts`): the Python
    version and the package index, and where the pin came from. A definition that pins none gets the fence's own default,
    and the receipt says so. Never the script's header, its folder or a setting of uv's (tools/fence.py, A5-01, A5-05)."""
    root = Path(root or FACTORY)
    try:
        block = (definition_of(root).get("scripts") or {})
    except Refused:
        block = {}
    if not isinstance(block, dict) or not block.get("python"):
        return dict(fence.PIN)
    return {"python": str(block["python"]), "package_index": str(block.get("package_index") or fence.PIN["package_index"]),
            "from": f"the definition ({root.name}/factory.yaml, scripts), version {definition_of(root).get('version')}"}


def definition_stamp(root: Path, lock: dict | None = None) -> dict:
    """Which definition a command read: its folder, the checksum of the whole tree, the version it gives itself,
    whether it is this factory's own (the factory/ folder in the repository the study tool is in), and whether it
    is the one the lock recorded."""
    root = Path(root).resolve()
    spec = definition_of(root)
    tree = definition_tool().tree_checksum(root)
    beside = root == FACTORY.resolve()
    whole = definition_tool().stamp(root)
    bases = [{k: b.get(k) for k in ("name", "kind", "reference", "source", "commit", "sha256")}
             for b in common.knowledge_bases(root)]
    out = {"path": "factory/ (this factory's own)" if beside else str(root), "sha256": tree["sha256"], "files": tree["files"],
           "version": str(spec.get("version")), "models": whole["models"], "skills": whole["skills"],
           "knowledge": bases,
           "tools": definition_tool().tools_checksum(TOOL.parent),
           "this_factorys_own": beside, "remarks": []}
    if not beside:
        out["remarks"].append("this is not this factory's own definition (factory/): what it calls done is its own claim")
    locked = (lock or {}).get("data", {}).get("definition") if lock else None
    if locked:
        out["same_as_locked"] = locked.get("sha256") == out["sha256"] and (locked.get("tools") or out["tools"]) == out["tools"]
        if locked.get("tools") and locked["tools"] != out["tools"]:
            out["remarks"].append(f"the tools are not the tools the lock recorded (the lock recorded tools/ with sha256 "
                                  f"{locked['tools'].get('sha256')}, {locked['tools'].get('files')} files; here {out['tools']['sha256']}, {out['tools']['files']} files)")
        if not out["same_as_locked"]:
            out["remarks"].append(f"this is not the definition the lock recorded (the lock recorded version {locked.get('version')}, "
                                  f"sha256 {locked.get('sha256')})")
            for agent in sorted(set(locked.get("models") or {}) | set(out["models"])):
                was, is_ = (locked.get("models") or {}).get(agent), out["models"].get(agent)
                if was != is_:
                    out["remarks"].append(f"the agent `{agent}` declared {was} at the lock and declares {is_} now")
            for skill in sorted(set(locked.get("skills") or {}) | set(out["skills"])):
                if (locked.get("skills") or {}).get(skill) != out["skills"].get(skill):
                    out["remarks"].append(f"the skill `{skill}` is not the skill the lock recorded (its checksum differs, or it was added or removed)")
        was_bases = {b.get("name"): b for b in locked.get("knowledge") or [] if isinstance(b, dict)}
        for b in bases:
            w = was_bases.get(b["name"])
            if w and b["kind"] == "own" and None not in (w.get("sha256"), b["sha256"]) and w.get("sha256") != b["sha256"]:
                out["remarks"].append(f"this repository's own knowledge base `{b['name']}` changed since the lock (it is read in place, so the lock "
                                      "records it and does not block on it: pages are accepted into it while a study waits)")
    return out


def models_report(ev: list, definition: dict) -> dict:
    """The models, both ways: what the definition's agents declare, and what the log's agent events recorded.
    Both are declarations. A recorded model that no agent of the definition declares is remarked on, because
    it means the work was done by something the definition does not describe."""
    declared = definition.get("models") or {}
    recorded = models_recorded(ev)
    known = {m.get("model") for m in declared.values()}
    out = {"declared_by_the_definition": declared, "recorded_in_the_log": recorded,
           "note": "a model is declared by the definition and by whoever calls the tool; nothing proves which model answered", "remarks": []}
    for actor, models in recorded.items():
        for m in models:
            if m not in known:
                out["remarks"].append(f"{actor} wrote under the model `{m}`, which no agent of this definition declares")
    return out
