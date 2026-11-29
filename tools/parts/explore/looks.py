# Part of tools/explore.py: a look run in a scratch folder of its own, and notebooks (marimo, Jupyter). Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("looks")`), so every name here is the tool's and the tool's are its.

# ---- a look runs in a folder of its own ---------------------------------------
def inside(folder: Path, f: Path) -> bool:
    """Is a path, read as it is written and not through its links, inside a folder?"""
    return Path(os.path.normpath(f)).is_relative_to(Path(os.path.normpath(folder)))


def working_places(x: Exploration) -> list:
    """The places outside the exploration that it declared, at its start, as working data: files and folders."""
    places = (x.started()["data"]["set_aside"].get("working") or {}).get("places") or []
    return [Path(os.path.normpath(x.d / p)).resolve() for p in places]


def place_problem(x: Exploration, shown: str, f: Path) -> str | None:
    """Why a look may not be given a file: it is neither one of the exploration's own files nor in a place the
    exploration declared as working data when it started. This, and not the reading of what a file holds, is what
    keeps set-aside data out of a look: data nobody declared as working data is not there to be named."""
    real = f.resolve()
    if real.is_relative_to(x.d) or any(real == q or real.is_relative_to(q) for q in working_places(x)):
        return None
    return (f"`{shown}` is outside the exploration and is not in a place this exploration declared as working data when it started "
            "(`start --working-data`): a look reads the exploration's own files and the declared working data, and nothing else")


def word_problems(x: Exploration, word: str) -> tuple:
    """Read one word of a look's command the way the fence reads it: (why it cannot be confined, the existing files
    it names). A word names a file as itself or after an `=`. Everything else a script could turn into a path the
    tool never read is refused: a folder, a pattern, a tilde, a variable, several paths joined into one word, and a
    path that leaves the exploration and is not an existing file."""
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
                problems.append(f"the word `{word}` names a folder (`{c}`): a look names each file it reads, so the tool can read it first")
            else:
                problems.append(f"the word `{word}` names something that is neither a file nor a folder")
        else:
            pieces = [q for q in JOINS.split(c) if q and q != c]
            held = [q for q in pieces if (x.d / q).exists() and ("/" in q or (x.d / q).is_file())]
            if held:
                problems.append(f"the word `{word}` holds the path `{held[0]}` joined to other things: name each file as a word of "
                                "its own, or after an `=`")
            elif Path(c).is_absolute() or ".." in Path(c).parts or any(".." in Path(q).parts or Path(q).is_absolute() for q in pieces):
                problems.append(f"the word `{word}` names a place outside the exploration that is not an existing file: a look "
                                "reads the files its command names and writes inside its own folder")
    return problems, files[:1]


def environment_problems(env: dict, sa: dict) -> list:
    """Why the environment a look would be given cannot be passed on: a variable that names an existing path is a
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
    """Where a file goes in the scratch folder: its own place when it is inside the exploration, `outside/` when not."""
    if inside(x.d, src) and Path(os.path.normpath(src)) != x.d:
        at = Path(os.path.normpath(src)).relative_to(x.d).as_posix()
    else:
        at = f"outside/{prefix}{src.name}"
    if at in taken and taken[at] != src:
        raise Refused(f"two files of this look would land at `{at}` in its scratch folder ({taken[at]} and {src}): give them different names")
    if at.split("/")[0] == "outside" and inside(x.d, src):
        raise Refused(f"`{at}`: a look keeps the folder `outside/` for files from outside the exploration; name that file another way")
    taken[at] = src
    return at


fence = sf.fence  # how a script the tools do not trust is run (tools/fence.py); the study tool runs a plan's commands the same way


def landlock() -> int:
    """The version of the kernel's Landlock this machine has, or 0."""
    return fence.landlock()


def children() -> list:
    return fence.children()


def kept_place(rel: str) -> bool:
    return rel in KEPT_FILES or rel.split("/")[0] in KEPT_PLACES


def run_in_scratch(x: Exploration, sa: dict, argv_as_run: list, launcher_words: list, placed: list, merged: bool = False,
                   then: list | None = None) -> dict:
    """Run a look's command in a new scratch folder that holds the files it was given and nothing else, with the
    exploration log held so that no command of this tool can write to the exploration meanwhile. The script gets an
    interpreter prepared before it starts, an environment the tool builds, and the kernel fence where the machine has
    one (tools/fence.py). With `then` (the words after the interpreter), a second command runs after the first, in the
    same folder, fence and interpreter, when the first ended well: a notebook's page is exported that way. Returns what
    happened; nothing the script wrote is put into the exploration here."""
    scratch = fence.make_scratch("sf-look-")
    work = scratch / "work"
    try:
        (work / "figures").mkdir()
        for f in placed:
            dest = work / f["at"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(os.path.normpath(x.d / f["from"])), dest)
            if f.get("sha256") and sf.sha_file(dest) != f["sha256"]:  # the copy the script gets is the file the fence read, by checksum
                raise Refused(f"`{f['word']}` changed between the fence's reading of it and its copy into the look's folder; nothing was run")
        script = next((work / f["at"] for f in placed if f.get("role") == "script"), work / placed[0]["at"])
        try:
            ready = fence.prepare_interpreter(list(launcher_words), script, scratch / "private", pin=sf.scripts_pin(), untrusted=[x.d])
        except fence.Cannot as why:
            raise Refused(f"the look was not run: {why}")
        words = [ready["python"], *argv_as_run[len(launcher_words):]]
        env = fence.minimal_environment(scratch, ready["python"], mark=("SF_INSIDE_A_LOOK", x.d.name))
        never_read = [str(x.d), str(x.log), str(HERE / "explore.py")] + [str(q) for q in sa.get("paths") or []]
        before = x.listing()
        with x.held():  # the log is held for as long as the script runs: a tool called from inside it cannot add to the log
            log_before = x.log.read_bytes()
            try:
                ran = fence.run_fenced(words, work, env, scratch, [*ready["read"], str(scratch / "private")],
                                       [str(scratch / sub) for sub in ("work", "tmp", "cache", "home")], never_read=never_read,
                                       never_write=[str(x.d)], kernel=bool(landlock()), merged=merged)
            except fence.Cannot as why:
                raise Refused(f"the look was not run: {why}")
            log_changed = not x.log.is_file() or x.log.is_symlink() or x.log.read_bytes() != log_before
            second = None
            if then and not ran["not_run"] and ran["code"] == 0 and not log_changed:
                try:
                    second = fence.run_fenced([ready["python"], *then], work, env, scratch, [*ready["read"], str(scratch / "private")],
                                              [str(scratch / sub) for sub in ("work", "tmp", "cache", "home")], never_read=never_read,
                                              never_write=[str(x.d)], kernel=bool(landlock()))
                except fence.Cannot as why:
                    second = {"code": 127, "out": "", "err": str(why), "not_run": True, "left_alive": 0, "ended": 0, "fence": {"why_not": str(why)}}
                log_changed = not x.log.is_file() or x.log.is_symlink() or x.log.read_bytes() != log_before
        if log_changed:  # put back, byte for byte, what stood before the script ran
            if x.log.is_symlink() or x.log.is_dir():
                x.log.unlink() if x.log.is_symlink() else shutil.rmtree(x.log)
            x.log.write_bytes(log_before)
        if ran["not_run"]:
            raise Refused("the look was not run: this machine has a kernel fence, and it could not be put up or did not hold ("
                          + str(ran["fence"].get("why_not")) + "). A look does not fall back to running without it")
        code, out, err, ended = ran["code"], ran["out"], ran["err"], ran["ended"]
        after = x.listing()
        meddled = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        for k in meddled:  # a file the script put into the exploration itself is taken out again; one it changed cannot be put back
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
        if second is not None:  # what the second command left running, or changed where the tools run from, counts as the look's
            ended += second.get("ended") or 0
            ran["left_alive"] += second.get("left_alive") or 0
            if (second.get("fence") or {}).get("tools_changed"):
                ran["fence"]["tools_changed"] = sorted(set(ran["fence"].get("tools_changed") or []) | set(second["fence"]["tools_changed"]))
        return {"code": code, "out": out, "err": err, "ended": ended, "confined": ran["confined"], "fence": ran["fence"],
                "left_alive": ran["left_alive"], "interpreter": ready["how"], "settings": ready["settings"], "environment": sorted(env),
                "interpreter_file": ready.get("interpreter"),
                "log_changed": log_changed, "meddled": meddled, "new": new, "changed": changed, "odd": odd, "scratch": scratch,
                "then": None if second is None else {k: second.get(k) for k in ("code", "out", "err", "not_run", "confined")}
                | {"why_not": (second.get("fence") or {}).get("why_not")}}
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise


# ---- notebooks ---------------------------------------------------------------------------------------
# A marimo notebook is a Python file that runs as a script (`python NOTEBOOK`), its cells in the order they depend on each
# other; it keeps its dependencies inline (PEP 723). As a look it runs in the fence like any script. A Jupyter notebook is
# JSON that can carry outputs, data among them, and its cells may have been run in any order: given as a look, it is stripped
# of what it carries and converted (`marimo convert`), and the conversion is run. A session is marimo's editor in the fence.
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
    """Do the file's inline dependencies (PEP 723) name marimo, so that the interpreter the fence prepares can run it?"""
    deps = (fence.inline_metadata(text) or {}).get("dependencies") or []
    return any(re.split(r"[\s<>=!~\[;@(]", str(d).strip(), maxsplit=1)[0].lower().replace("_", "-") == "marimo" for d in deps)


def marimo_installed(python: str) -> str | None:
    """The version of marimo in a prepared environment, from its own record of what is installed, or None."""
    env = Path(python).parent.parent
    found = sorted(env.glob("lib/python*/site-packages/marimo-*.dist-info")) + sorted(env.glob("Lib/site-packages/marimo-*.dist-info"))
    return found[0].name[len("marimo-"):-len(".dist-info")] if found else None


def ipynb_left(nb: dict) -> dict:
    """What a Jupyter notebook carries beside its code and its words: outputs, execution counts, attachments, timings and the
    state of its widgets. Data can hide in any of them."""
    left = {"outputs": 0, "execution_counts": 0, "attachments": 0, "timings": 0, "widget_state": 0}
    for c in nb.get("cells") or []:
        if isinstance(c, dict):
            left["outputs"] += len(c.get("outputs") or [])
            left["execution_counts"] += c.get("execution_count") is not None
            left["attachments"] += len(c.get("attachments") or {})
            left["timings"] += bool((c.get("metadata") or {}).get("execution"))
    left["widget_state"] += bool((nb.get("metadata") or {}).get("widgets"))
    return left


def stripped_ipynb(nb: dict) -> dict:
    """The notebook without what `ipynb_left` counts: its code, its words and its other metadata as they were."""
    nb = json.loads(json.dumps(nb))
    for c in nb.get("cells") or []:
        if isinstance(c, dict):  # every kind of cell: a markdown or raw cell given outputs carries them as a code cell would (A5-08)
            if c.get("cell_type") == "code":
                c["outputs"], c["execution_count"] = [], None
            else:
                c.pop("outputs", None)
                c.pop("execution_count", None)
            c.pop("attachments", None)
            if isinstance(c.get("metadata"), dict):
                c["metadata"].pop("execution", None)
    if isinstance(nb.get("metadata"), dict):
        nb["metadata"].pop("widgets", None)
    return nb


def read_ipynb(f: Path, shown: str) -> dict:
    try:
        nb = json.loads(f.read_text())
    except (OSError, ValueError, UnicodeDecodeError):
        raise Refused(f"`{shown}` is not a Jupyter notebook the tool can read (JSON, nbformat 4)")
    if not isinstance(nb, dict) or nb.get("nbformat") != 4 or not isinstance(nb.get("cells"), list):
        raise Refused(f"`{shown}` is not a Jupyter notebook in nbformat 4")
    return nb


def ipynb_problems(folder: Path) -> list:
    """Every Jupyter notebook kept in a folder that still carries outputs or anything else data could hide in."""
    p = []
    for f in sorted(folder.rglob("*.ipynb")):
        if f.is_symlink() or not f.is_file():
            continue
        rel = f.relative_to(folder).as_posix()
        try:
            left = {k: v for k, v in ipynb_left(read_ipynb(f, rel)).items() if v}
        except Refused as r:
            p.append(str(r))
            continue
        if left:
            p.append(f"the Jupyter notebook {rel} carries " + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in left.items())
                     + ": a notebook is kept only stripped, because data can hide there")
    return p


def run_marimo(x: Exploration, sa: dict, files: dict, words: list) -> tuple:
    """Run marimo itself (`python -m marimo WORDS`) inside the fence, in a scratch folder holding only FILES ({name: path}), with
    an interpreter prepared from the marimo the tool names. (what ran, the scratch folder); the caller removes the folder."""
    scratch = fence.make_scratch("sf-marimo-")
    try:
        stub = scratch / "private" / "marimo-only.py"
        stub.write_text(f'# /// script\n# requires-python = ">=3.11"\n# dependencies = ["{MARIMO}"]\n# ///\n')
        for name, src in files.items():
            shutil.copyfile(src, scratch / "work" / name)
        ready = fence.prepare_interpreter(["uv", "run"], stub, scratch / "private", pin=sf.scripts_pin(), untrusted=[x.d])
        env = fence.minimal_environment(scratch, ready["python"], mark=("SF_INSIDE_A_LOOK", x.d.name))
        with x.held():
            ran = fence.run_fenced([ready["python"], "-m", "marimo", *words], scratch / "work", env, scratch,
                                   [*ready["read"], str(scratch / "private")], [str(scratch / sub) for sub in ("work", "tmp", "cache", "home")],
                                   never_read=[str(x.d), str(x.log), str(HERE / "explore.py")] + [str(q) for q in sa.get("paths") or []],
                                   never_write=[str(x.d)], kernel=bool(landlock()))
        if ran["not_run"]:
            raise Refused("marimo was not run: this machine has a kernel fence, and it could not be put up or did not hold ("
                          + str(ran["fence"].get("why_not")) + ")")
        ran["marimo"] = marimo_installed(ready["python"])
        return ran, scratch
    except fence.Cannot as why:
        shutil.rmtree(scratch, ignore_errors=True)
        raise Refused(f"marimo was not run: {why}")
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise


def converted_header(word: str, stripped_sha: str) -> str:
    return (f'# /// script\n# requires-python = ">=3.11"\n# dependencies = ["{MARIMO}"]\n# ///\n'
            f"# Converted from {word} (sha256 {stripped_sha}, outputs stripped) by explore.py with `marimo convert`.\n"
            "# Add the packages its cells import to the dependencies above, then run this file as a look: `uv run` it.\n")


def convert_jupyter(x: Exploration, a, sa: dict, argv: list, at: int) -> tuple:
    """A Jupyter notebook given as a look (`uv run looks/NAME.ipynb`): stripped of its outputs in place, converted beside it to
    a marimo notebook (looks/NAME.py) inside the fence, and the conversion run as the look. (the command with the converted
    notebook in the Jupyter notebook's place, what was done)."""
    word = argv[at]
    f = x.d / word
    if Path(word).is_absolute() or ".." in Path(word).parts or f.is_symlink() or not f.is_file():
        raise Refused(f"`{word}`: a Jupyter notebook given as a look is a file in the exploration, such as looks/NAME.ipynb")
    problems = file_problems(f, sa, word)
    if problems:
        x.add(a.by, "look.refused", {"argv": argv, "why": a.why, "refused_because": problems})
        raise Refused("this Jupyter notebook names what was set aside (in its code or in the outputs it carries), so it is neither "
                      "stripped nor run (the refusal is logged): " + "; ".join(problems[:4]))
    nb = read_ipynb(f, word)
    given, left = sf.sha_file(f), ipynb_left(nb)
    if any(left.values()):
        f.write_text(json.dumps(stripped_ipynb(nb), indent=1, ensure_ascii=False) + "\n")
    stripped = sf.sha_file(f)
    target = f.with_suffix(".py")
    rel = target.relative_to(x.d).as_posix()
    ran, scratch = run_marimo(x, sa, {f.name: f}, ["-q", "-y", "convert", f.name, "-o", target.name])
    try:
        made = scratch / "work" / target.name
        if ran["code"] != 0 or not made.is_file() or made.is_symlink():
            raise Refused(f"`marimo convert` could not convert `{word}` (exit {ran['code']}): " + (ran["err"] or ran["out"]).strip()[-400:])
        body = converted_header(word, stripped) + made.read_text()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    if not marimo_notebook(body):
        raise Refused(f"what `marimo convert` made of `{word}` is not a marimo notebook the tool can read")
    if target.exists() and (target.is_symlink() or target.read_text(errors="replace") != body):
        raise Refused(f"`{rel}` exists and is not this notebook's conversion as it stands (it was edited, or the notebook changed): run it "
                      f"as a look (`-- uv run {rel}`), or move it away to convert `{word}` again")
    target.write_text(body)
    done = {"from": word, "sha256_given": given, "stripped": left, "sha256_stripped": stripped, "to": rel, "sha256": sf.sha_file(target),
            "by": "marimo convert", "marimo": ran.get("marimo"), "confined": ran["confined"]}
    x.add(a.by, "notebook.converted", done)
    return [*argv[:at], rel, *argv[at + 1:]], done
