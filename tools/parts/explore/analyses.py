# Part of tools/explore.py: an analysis run in a scratch folder of its own, and marimo notebooks. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("analyses")`), so every name here is the tool's and the tool's are its.

# ---- an analysis runs in a folder of its own ---------------------------------------
def inside(folder: Path, f: Path) -> bool:
    """Is a path, read as it is written and not through its links, inside a folder?"""
    return Path(os.path.normpath(f)).is_relative_to(Path(os.path.normpath(folder)))


def working_places(x: Exploration) -> list:
    """The places outside the exploratory study that it declared, at its start, as working data: files and folders."""
    places = (x.started()["data"]["held_out"].get("working") or {}).get("places") or []
    return [Path(os.path.normpath(x.d / p)).resolve() for p in places]


def place_problem(x: Exploration, shown: str, f: Path) -> str | None:
    """Why an analysis may not be given a file: it is neither one of the exploratory study's own files nor in a place the
    exploratory study declared as working data when it started. This, and not the reading of what a file holds, is what
    keeps held-out data out of an analysis: data nobody declared as working data is not there to be named."""
    real = f.resolve()
    if real.is_relative_to(x.d) or any(real == q or real.is_relative_to(q) for q in working_places(x)):
        return None
    return (f"`{shown}` is outside the exploratory study and is not in a place this exploratory study declared as working data when it started "
            "(`start --working-data`): an analysis reads the exploratory study's own files and the declared working data, and nothing else")


def word_problems(x: Exploration, word: str) -> tuple:
    """Read one word of an analysis's command the way the sandbox reads it: (why it cannot be confined, the existing files
    it names). A word names a file as itself or after an `=`. Everything else a script could turn into a path the
    tool never read is refused: a folder, a pattern, a tilde, a variable, several paths joined into one word, and a
    path that leaves the exploratory study and is not an existing file."""
    problems, files = [], []
    whole = (x.d / word).exists() or (x.d / word).is_symlink() or "=" not in word
    for c in [word if whole else word.split("=", 1)[1]]:
        if not c or c == "{python}":
            continue
        f = x.d / c
        if c.startswith("~"):
            problems.append(f"the word `{word}` is a tilde path, which a script would expand itself: name the file by its path")
        elif "$" in c or re.fullmatch(r"%\w+%", c):
            problems.append(f"the word `{word}` names a variable, which a script would expand itself: name the file by its path")
        elif set(c) & PATTERN:
            problems.append(f"the word `{word}` holds a pattern ({' '.join(sorted(set(c) & PATTERN))}), which a script would expand "
                            "into files the tool never read: name each file")
        elif c.casefold().startswith("file:"):
            problems.append(f"the word `{word}` is a file address: name the file by its path")
        elif f.is_symlink() or f.exists():
            if f.is_file():
                files.append((c, f))
            elif f.is_dir():
                problems.append(f"the word `{word}` names a folder (`{c}`): an analysis names each file it reads, so the tool can read it first")
            else:
                problems.append(f"the word `{word}` names something that is neither a file nor a folder")
        else:
            pieces = [q for q in JOINS.split(c) if q and q != c]
            held = [q for q in pieces if (x.d / q).exists() and ("/" in q or (x.d / q).is_file())]
            if held:
                problems.append(f"the word `{word}` holds the path `{held[0]}` joined to other things: name each file as a word of "
                                "its own, or after an `=`")
            elif Path(c).is_absolute() or ".." in Path(c).parts or any(".." in Path(q).parts or Path(q).is_absolute() for q in pieces):
                problems.append(f"the word `{word}` names a place outside the exploratory study that is not an existing file: an analysis "
                                "reads the files its command names and writes inside its own folder")
    return problems, files[:1]


def environment_problems(env: dict, sa: dict) -> list:
    """Why the environment an analysis would be given cannot be passed on: a variable that names an existing path is a
    way to hand a script a file the tool never read."""
    p = []
    for k, v in sorted(env.items()):
        if k in PLACES_OF_THE_LAUNCHER:  # the launcher's own places: a file among them is read like a named file
            p += file_problems(Path(v), sa, f"the file the variable {k} names") if os.path.isfile(v) else []
            continue
        if (k in ("PATH", "HOME", "TMPDIR", "TERM", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ") or k.startswith("XDG_")
                or k.upper() in sf.CERTIFICATES_AND_PROXIES):
            continue
        if os.sep in v and os.path.exists(os.path.expanduser(v)):
            p.append(f"the variable {k} names an existing path ({v}), which a script could read without the command naming it: "
                     "unset it, and name the file in the command")
        p += text_problems(v, sa, f"the variable {k}")
    return p


def place(x: Exploration, src: Path, taken: dict, prefix: str = "") -> str:
    """Where a file goes in the scratch folder: its own place when it is inside the exploratory study, `outside/` when not."""
    if inside(x.d, src) and Path(os.path.normpath(src)) != x.d:
        at = Path(os.path.normpath(src)).relative_to(x.d).as_posix()
    else:
        at = f"outside/{prefix}{src.name}"
    if at in taken and taken[at] != src:
        raise Refused(f"two files of this analysis would land at `{at}` in its scratch folder ({taken[at]} and {src}): give them different names")
    if at.split("/")[0] == "outside" and inside(x.d, src):
        raise Refused(f"`{at}`: an analysis keeps the folder `outside/` for files from outside the exploratory study; name that file another way")
    taken[at] = src
    return at


sandbox = sf.sandbox  # how a script the tools do not trust is run (tools/sandbox.py); the study tool runs a plan's commands the same way


def landlock() -> str | None:
    """The kernel sandbox this machine has (`sandbox.backend`: landlock on Linux, seatbelt on macOS), or None. Named for the first."""
    return sandbox.backend()


def children() -> list:
    return sandbox.children()


def kept_place(rel: str) -> bool:
    return rel in KEPT_FILES or rel.split("/")[0] in KEPT_PLACES


def run_in_scratch(x: Exploration, sa: dict, argv_as_run: list, launcher_words: list, placed: list, merged: bool = False,
                   then: list | None = None) -> dict:
    """Run an analysis's command in a new scratch folder that holds the files it was given and nothing else, with the
    exploratory study log held so that no command of this tool can write to the exploratory study meanwhile. The script gets an
    interpreter prepared before it starts, an environment the tool builds, and the kernel sandbox where the machine has
    one (tools/sandbox.py). With `then` (the words after the interpreter), a second command runs after the first, in the
    same folder, sandbox and interpreter, when the first ended well: a notebook's page is exported that way. Returns what
    happened; nothing the script wrote is put into the exploratory study here."""
    scratch = sandbox.make_scratch("sf-analysis-")
    work = scratch / "work"
    try:
        (work / "figures").mkdir()
        for f in placed:
            dest = work / f["at"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            got = place_working(Path(os.path.normpath(x.d / f["from"])), dest, f.get("sha256"), f.get("role") != "script")
            if got:
                f["given"] = got  # a Parquet file: the analysis is given the copy the tool wrote from its columns' values (A7-07)
        script = next((work / f["at"] for f in placed if f.get("role") == "script"), work / placed[0]["at"])
        try:
            ready = sandbox.Prepared(launcher_words, script, scratch, pin=sf.scripts_pin(), untrusted=[x.d], mark=("SF_INSIDE_AN_ANALYSIS", x.d.name))
        except sandbox.Cannot as why:
            raise Refused(f"the analysis was not run: {why}")
        kept_from = {"never_read": [str(x.d), str(x.log), str(HERE / "explore.py")] + [str(q) for q in sa.get("paths") or []],
                     "never_write": [str(x.d)]}
        before = x.listing()
        with x.held():  # the log is held for as long as the script runs: a tool called from inside it cannot add to the log
            log_before = x.log.read_bytes()
            try:
                ran = ready.run(argv_as_run[len(launcher_words):], work, kernel=bool(landlock()), merged=merged, **kept_from)
            except sandbox.Cannot as why:
                raise Refused(f"the analysis was not run: {why}")
            log_changed = not x.log.is_file() or x.log.is_symlink() or x.log.read_bytes() != log_before
            second = None
            if then and not ran["not_run"] and ran["code"] == 0 and not log_changed:
                try:
                    second = ready.run(then, work, kernel=bool(landlock()), **kept_from)
                except sandbox.Cannot as why:
                    second = {"code": 127, "out": "", "err": str(why), "not_run": True, "left_alive": 0, "ended": 0, "sandbox": {"why_not": str(why)}}
                log_changed = not x.log.is_file() or x.log.is_symlink() or x.log.read_bytes() != log_before
        if log_changed:  # put back, byte for byte, what stood before the script ran
            if x.log.is_symlink() or x.log.is_dir():
                x.log.unlink() if x.log.is_symlink() else shutil.rmtree(x.log)
            x.log.write_bytes(log_before)
        why_not = sandbox.judged(ran, "the analysis")["not_run"]
        if why_not is not None:
            raise Refused("the analysis was not run: this machine has a kernel sandbox, and it could not be put up or did not hold ("
                          + why_not + "). An analysis does not fall back to running without it")
        code, out, err, ended = ran["code"], ran["out"], ran["err"], ran["ended"]
        after = x.listing()
        meddled = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        for k in meddled:  # a file the script put into the exploratory study itself is taken out again; one it changed cannot be put back
            if k not in before:
                with contextlib.suppress(OSError):
                    (x.d / k).unlink()
        given = {f["at"]: f["sha256"] for f in placed}
        new, changed, odd = {}, [], []
        for base, dirs, files in os.walk(work):
            dirs.sort()
            for name in sorted(files) + [d for d in dirs if (Path(base) / d).is_symlink()]:
                q = Path(base) / name
                rel = q.relative_to(work).as_posix()
                if q.is_symlink() or not q.is_file():
                    odd.append(rel)
                elif rel in given:
                    if sf.sha_file(q) != given[rel]:
                        changed.append(rel)
                else:
                    new[rel] = q
        if second is not None:  # what the second command left running, or changed where the tools run from, counts as the analysis's
            ended += second.get("ended") or 0
            ran["left_alive"] += second.get("left_alive") or 0
            if (second.get("sandbox") or {}).get("tools_changed"):
                ran["sandbox"]["tools_changed"] = sorted(set(ran["sandbox"].get("tools_changed") or []) | set(second["sandbox"]["tools_changed"]))
        return {"code": code, "out": out, "err": err, "ended": ended, "confined": ran["confined"], "sandbox": ran["sandbox"],
                "left_alive": ran["left_alive"], "interpreter": ready.how, "settings": ready.settings, "environment": sorted(ready.env),
                "interpreter_file": ready.interpreter,
                "log_changed": log_changed, "meddled": meddled, "new": new, "changed": changed, "odd": odd, "scratch": scratch,
                "then": None if second is None else {k: second.get(k) for k in ("code", "out", "err", "not_run", "confined")}
                | {"why_not": (second.get("sandbox") or {}).get("why_not")}}
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise


# ---- notebooks ---------------------------------------------------------------------------------------
# A marimo notebook is a Python file that runs as a script (`python NOTEBOOK`), its cells in the order they depend on each
# other; it keeps its dependencies inline (PEP 723). As an analysis it runs in the sandbox like any script.
def marimo_notebook(text: str) -> bool:
    """Is this Python file a marimo notebook as marimo reads one: `import marimo`, `app = marimo.App(...)` and cells under
    `@app.cell`? Read from the file's syntax; nothing in it is run."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return False
    imported = any(isinstance(n, ast.Import) and any(m.name == "marimo" and m.asname in (None, "marimo") for m in n.names) for n in tree.body)
    app = any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "app" for t in n.targets)
              and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == "App"
              and isinstance(n.value.func.value, ast.Name) and n.value.func.value.id == "marimo" for n in tree.body)

    def cell(d) -> bool:
        d = d.func if isinstance(d, ast.Call) else d
        return isinstance(d, ast.Attribute) and d.attr in ("cell", "function", "class_definition") and isinstance(d.value, ast.Name) and d.value.id == "app"
    cells = any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and any(cell(d) for d in n.decorator_list) for n in tree.body)
    return imported and app and cells


def declares_marimo(text: str) -> bool:
    """Do the file's inline dependencies (PEP 723) name marimo, so that the interpreter the sandbox prepares can run it?"""
    deps = (sandbox.inline_metadata(text) or {}).get("dependencies") or []
    return any(re.split(r"[\s<>=!~\[;@(]", str(d).strip(), maxsplit=1)[0].lower().replace("_", "-") == "marimo" for d in deps)


def marimo_installed(python: str) -> str | None:
    """The version of marimo in a prepared environment, from its own record of what is installed, or None."""
    env = Path(python).parent.parent
    found = sorted(env.glob("lib/python*/site-packages/marimo-*.dist-info")) + sorted(env.glob("Lib/site-packages/marimo-*.dist-info"))
    return found[0].name[len("marimo-"):-len(".dist-info")] if found else None


def run_marimo(x: Exploration, sa: dict, files: dict, words: list) -> tuple:
    """Run marimo itself (`python -m marimo WORDS`) inside the sandbox, in a scratch folder holding only FILES ({name: path}), with
    an interpreter prepared from the marimo the tool names. (what ran, the scratch folder); the caller removes the folder."""
    scratch = sandbox.make_scratch("sf-marimo-")
    try:
        stub = scratch / "private" / "marimo-only.py"
        stub.write_text(f'# /// script\n# requires-python = ">=3.11"\n# dependencies = ["{MARIMO}"]\n# ///\n')
        for name, src in files.items():
            shutil.copyfile(src, scratch / "work" / name)
        ready = sandbox.Prepared(["uv", "run"], stub, scratch, pin=sf.scripts_pin(), untrusted=[x.d], mark=("SF_INSIDE_AN_ANALYSIS", x.d.name))
        with x.held():
            ran = ready.run(["-m", "marimo", *words], scratch / "work", kernel=bool(landlock()), never_write=[str(x.d)],
                            never_read=[str(x.d), str(x.log), str(HERE / "explore.py")] + [str(q) for q in sa.get("paths") or []])
        why_not = sandbox.judged(ran, "marimo")["not_run"]
        if why_not is not None:
            raise Refused("marimo was not run: this machine has a kernel sandbox, and it could not be put up or did not hold (" + why_not + ")")
        ran["marimo"] = marimo_installed(ready.python)
        return ran, scratch
    except sandbox.Cannot as why:
        shutil.rmtree(scratch, ignore_errors=True)
        raise Refused(f"marimo was not run: {why}")
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise


