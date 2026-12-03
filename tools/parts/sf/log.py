# Part of tools/sf.py: the study log: the Study, its hash chain, appends under a registration, held writes, the committed log. Not a tool and not a module of its own: sf.py runs this file from its source
# text in its own globals at the place it stood (`_part("log")`), so every name here is the tool's and the tool's are its.

class Study:
    default_model = None  # a model for every agent event of this process; only the self-tests and the blind test harness set it
    default_route = None  # `practice` in the self-tests and the blind test harness, which type their registrations; never set by a command

    def __init__(self, d):
        self.model = None  # the model the caller declares for the events of this command (--model)
        self.cost = None  # what the caller declares the step cost (--cost), never required
        given = Path(os.path.abspath(d))
        self.d = Path(d).resolve()
        if given.is_symlink() or given.parent.resolve() / given.name != self.d:
            raise Refused(f"the study directory {given} is reached through a symlink (it is really {self.d}). The record of "
                          "what has been unblinded sits beside the real directory, so name the real directory")
        self.log = self.d / "study-log.jsonl"
        self.plan_path = self.d / "analysis-plan.yaml"

    # ---- the study log --------------------------------------------------
    @staticmethod
    def _parse(text: str) -> list:
        out = []
        for i, ln in enumerate(text.splitlines()):
            if not ln.strip():
                continue
            try:
                e = json.loads(ln)
                if not isinstance(e, dict) or not {"seq", "at", "actor", "kind", "data", "prev", "hash"} <= set(e):
                    raise ValueError("not an event")
            except ValueError:
                raise Refused(f"the study log has an unreadable line ({i + 1})")
            out.append(e)
        return out

    def events(self) -> list:
        return self._parse(self.log.read_text()) if self.log.exists() else []

    @staticmethod
    def _digest(prev: str, body: dict) -> str:
        return hashlib.sha256((prev + json.dumps(body, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()

    def _chain(self, ev: list) -> list:
        prev = "genesis"
        for i, e in enumerate(ev):
            body = {k: e[k] for k in ("seq", "at", "actor", "kind", "data")}
            if "model" in e:  # the model that wrote an agent's event is part of what the hash covers
                body["model"] = e["model"]
            if "cost" in e:  # and so is a cost declared with it
                body["cost"] = e["cost"]
            if e["seq"] != i or e["prev"] != prev or e["hash"] != self._digest(prev, body):
                return [f"study log broken at event {i} ({e.get('kind')})"]
            prev = e["hash"]
        return []

    def chain_problems(self) -> list:
        try:
            return self._chain(self.events())
        except Refused as r:
            return [str(r)]

    @contextlib.contextmanager
    def held(self):
        """The study log, held for one writer. Whatever is decided from the log and then written to it (the
        unblindings allowed, then the unblinding) is decided while it is held, so two commands cannot both pass."""
        self.d.mkdir(parents=True, exist_ok=True)
        with self.log.open("a+") as f:
            if fcntl:
                fcntl.flock(f, fcntl.LOCK_EX)
            yield f

    def read_held(self, f) -> list:
        f.seek(0)
        ev = self._parse(f.read())
        if self._chain(ev):
            raise Refused("the study log does not check out; nothing more is written to it")
        return ev

    @staticmethod
    def check_actor(actor) -> None:
        if PLATFORM_ACTOR.fullmatch(actor or ""):
            return  # only `--record-merge` takes one, and it checks the merge and the platform's record before it writes
        if not ACTOR.fullmatch(actor or ""):
            raise Refused("the actor is human:<id> or agent:<id>")
        if actor.lower() in PLACEHOLDER_ACTORS:
            raise Refused(f"`{actor}` is the placeholder from the documents; give the actor's own id, such as human:jdoe")

    def check_writer(self, actor: str):
        """For an agent: the model it declares, checked as an event of its would be. Called before a command writes any file,
        so a refusal leaves nothing behind (a request folder with no event in the log was the fault)."""
        if not str(actor).startswith("agent:"):
            return None
        model = self.model or Study.default_model
        if not model:
            raise Refused(NO_MODEL)
        why = model_problem(model)
        if why:
            raise Refused(f"--model `{model}`: {why}")
        return str(model)

    def append(self, actor: str, kind: str, data: dict, f=None) -> dict:
        self.check_actor(actor)
        if PLATFORM_ACTOR.fullmatch(actor or "") and kind != "act.verification" and not (
                kind in ACTS_BY_PEOPLE + ("retry.recorded",) and data.get("route") == "pull-request" and data.get("merge")):
            raise Refused("an actor `platform:<host>` records two things only: a registration, a sign-off or a retry that was a merged pull "
                          "request (`--record-merge`), and the verification of one (`verify-acts`). Everything else is written by "
                          "human:<id> or agent:<id>")
        if f is None:
            with self.held() as g:
                return self._append(g, actor, kind, data)
        return self._append(f, actor, kind, data)

    def _append(self, f, actor: str, kind: str, data: dict) -> dict:
        ev = self.read_held(f)  # the chain is re-read while the file is held
        if any(e["kind"] == "study.closed" for e in ev) and kind not in ("note.resolved", "change.recorded", "act.verification", "library.written"):
            raise Refused("this study is closed; a new question is a new study that cites it")
        prev = ev[-1]["hash"] if ev else "genesis"
        body = {"seq": len(ev), "at": now(), "actor": actor, "kind": kind, "data": data}
        if str(actor).startswith("agent:"):
            body["model"] = self.check_writer(actor)
            if self.cost and kind not in ("criteria.fixed", "seed.drawn"):  # the tool's own records at a step carry none of its cost
                body["cost"] = dict(self.cost)
        e = {**body, "prev": prev, "hash": self._digest(prev, body)}
        f.write(json.dumps(e, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
        return e

    def committed_log(self) -> tuple:
        """(in a git work tree?, the study log as last committed or None).
        The commit history is the one record a workspace cannot quietly
        redo once it is pushed, so the unblinding and the log check lean on
        it. The tool takes any local commit; that the commit is a reviewed
        one on a protected branch is for the repository's settings on GitHub to hold."""
        try:
            top = git("-C", str(self.d), "rev-parse", "--show-toplevel")
            if top is None or top.returncode != 0:
                return False, None
            root = Path(top.stdout.strip()).resolve()
            rel = self.log.resolve().relative_to(root).as_posix()
            out = git("-C", str(root), "show", f"HEAD:{rel}")
            return True, (out.stdout if out and out.returncode == 0 else None)
        except (OSError, ValueError):
            return False, None

    def last(self, kind: str, **match):
        for e in reversed(self.events()):
            if e["kind"] == kind and all(e["data"].get(k) == v for k, v in match.items()):
                return e
        return None

    # ---- the analysis plan ----------------------------------------------
    def plan(self) -> dict:
        if not self.plan_path.is_file():
            raise Refused("there is no analysis-plan.yaml (the analysis plan) in this study")
        return load_plan_text(self.plan_path.read_text())

    def plan_sha(self) -> str:
        return sha_file(self.plan_path)

    def expand(self, token, plan: dict, study_dir: Path | None = None, seed: int | None = None) -> str:
        """A word of a command with its roots filled in. `study_dir` stands in for the study when the command runs
        in a scratch copy of it; a plan's other roots are always the real folders, which a command only reads. `{seed}`
        is the study's seed (study_seed) when a command is run, and stays as written everywhere else."""
        roots = plan.get("roots") if isinstance(plan.get("roots"), dict) else {}
        roots = {str(k): str((self.d / str(v)).resolve()) for k, v in roots.items()}
        method = MethodSettings(self.method_settings() if "{method." in str(token) else {})
        try:
            return str(token).format(study=str(study_dir or self.d), python=sys.executable,
                                     seed="{seed}" if seed is None else str(seed), method=method, **roots)
        except KeyError as e:
            if str(e.args[0] if e.args else "").startswith("method."):
                raise Refused(f"`{token}` reads the method's setting `{e.args[0]}`, which no layer of the settings sets (set it under "
                              f"`method:` in factory/settings.yaml; `sf.py settings` lists what is set)")
            known = ", ".join("{" + k + "}" for k in ["study", "python", "seed", *roots, "method.NAME"])
            raise Refused(f"`{token}` names a root the analysis plan does not define (it can use {known})")
        except (IndexError, ValueError, AttributeError):
            known = ", ".join("{" + k + "}" for k in ["study", "python", "seed", *roots, "method.NAME"])
            raise Refused(f"`{token}` names a root the analysis plan does not define (it can use {known})")

    def method_settings(self) -> dict:
        """The method's settings a plan's command reads as `{method.NAME}` (factory version 0.52.0): as the layers give them, or
        as the registration froze them."""
        return settings_tool().method_values(settings_values(study=self))

    def reads_method_settings(self, plan: dict) -> bool:
        return any("{method." in str(w) for _, argv in self.commands(plan) for w in argv)

    def method_names(self, plan: dict) -> list:
        """The names of the method's settings the plan's commands read (`{method.NAME}`), sorted, each once."""
        return sorted({m for _, argv in self.commands(plan) for w in argv for m in re.findall(r"\{method\.([A-Za-z0-9_]+)", str(w))})

    def word(self, token, plan: dict) -> Path:
        """What a word of a command points at. A relative word is read from the study directory, where the
        command will run, and never from the directory the tool was called from."""
        return self.d / self.expand(token, plan)

    def declared_outputs(self, plan: dict) -> dict:
        """The paths the plan says a step writes, resolved, each with what declares it: the held-out data path,
        every output record, and every `writes` entry. They are results, so they are not registered with the code."""
        out = {}

        def add(rel, what):
            if isinstance(rel, str) and rel:
                out.setdefault((self.d / rel).resolve(), what)
        held = (plan.get("data") or {}).get("held_out") or {}
        add(held.get("path"), "data.held_out.path")
        for t, spec in (plan.get("tests") or {}).items():
            spec = spec if isinstance(spec, dict) else {}
            add(spec.get("output_record"), f"tests.{t}.output_record")
            add(spec.get("data"), f"tests.{t}.data")
            for w in spec.get("writes") or []:
                add(w, f"tests.{t}.writes")
            for fig in figures_declared(spec):
                add(fig["file"], f"tests.{t}.figures")
        for i, reh in enumerate(plan.get("dry_runs") or []):
            reh = reh if isinstance(reh, dict) else {}
            add(reh.get("output_record"), f"dry_runs[{reh.get('id', i)}].output_record")
            for w in reh.get("writes") or []:
                add(w, f"dry_runs[{reh.get('id', i)}].writes")
            for fig in figures_declared(reh):
                add(fig["file"], f"dry_runs[{reh.get('id', i)}].figures")
        return out

    @staticmethod
    def commands(plan: dict) -> list:
        """Every command the plan would have the tool run, with where the plan says it."""
        out = []
        for t, spec in (plan.get("tests") or {}).items():
            spec = spec if isinstance(spec, dict) else {}
            for k in ("command", "fetch"):
                if isinstance(spec.get(k), list):
                    out.append((f"tests.{t}.{k}", spec[k]))
        for i, reh in enumerate(plan.get("dry_runs") or []):
            reh = reh if isinstance(reh, dict) else {}
            for j, st in enumerate(reh.get("steps") or []):
                if isinstance(st, list):
                    out.append((f"dry_runs[{reh.get('id', i)}].steps[{j}]", st))
        return out

    @staticmethod
    def importable(folder: Path) -> dict:
        """Everything Python could import from a folder, by path below it: every .py, every .pyc and extension
        module sitting in it, and everything of those kinds inside each sub-folder that is a package (it holds an
        __init__.py), all the way down. A file or a package added later changes this, which is the point."""
        out = {}
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            return out
        for p in entries:
            if p.is_file() and p.suffix in IMPORTABLE:
                out[p.name] = sha_file(p)
            elif p.is_dir() and p.name != "__pycache__" and (p / "__init__.py").is_file():
                for base, dirs, files in os.walk(p):
                    dirs[:] = sorted(x for x in dirs if x != "__pycache__")
                    for name in sorted(files):
                        if Path(name).suffix in IMPORTABLE:
                            q = Path(base) / name
                            out[q.relative_to(folder).as_posix()] = sha_file(q)
        return out

    def uv_picks_up(self) -> dict:
        """The settings `uv run` would read from the study directory, where the tool runs it, and from every
        folder above it, by path from the study (UV_READS). Only what exists is listed, so one that appears
        later shows as new."""
        out = {}
        for up, folder in enumerate([self.d, *self.d.parents]):
            for name in UV_READS:
                if (folder / name).is_file():
                    out["{study}/" + "../" * up + name] = sha_file(folder / name)
        return out

    def uv_environments(self) -> dict:
        """Every virtual environment folder `uv run` would find from the study directory or a folder above
        it, by path from the study, each as one checksum over its pyvenv.cfg and the interpreter it holds
        (uv runs that interpreter). What else is inside it is not hashed."""
        out = {}
        for up, folder in enumerate([self.d, *self.d.parents]):
            venv = folder / UV_ENVIRONMENT
            if venv.exists() or venv.is_symlink():
                parts = ("pyvenv.cfg", "bin/python", "bin/python3", "Scripts/python.exe")
                out["{study}/" + "../" * up + UV_ENVIRONMENT] = sha_text("\n".join(f"{part} {sha_file(venv / part)}" for part in parts))
        return out

    def code_hashes(self, plan: dict) -> dict:
        """Everything that decides a result is registered: the plan's code
        list; every existing file a test command, a fetch or a dry run
        step names, inside the study or outside it (a script, a generator
        of simulation study cases, a working-data fixture, a parameter
        file); and everything importable from the folder of one of those.
        The plan's declared outputs are left out. Keys are the unexpanded
        words, so the same plan hashes the same on another machine and
        from any directory the tool is called from."""
        tokens = [str(c) for c in plan["code"]]
        outputs = self.declared_outputs(plan)
        for _, argv in self.commands(plan):  # the script each command runs: bound even when absent, so the registration refuses
            launcher, script = launch(argv)
            if launcher and script not in tokens:
                tokens.append(script)
        for reh in plan.get("dry_runs") or []:
            tokens += [str(n) for n in (reh or {}).get("needs") or [] if str(n) not in tokens]
        for _, argv in self.commands(plan):
            for word in argv:
                word = str(word)
                for tok in ([word] + ([word.split("=", 1)[1]] if word.startswith("-") and "=" in word else [])):
                    if tok in tokens or tok == "{python}" or "{seed}" in tok or not tok:
                        continue  # the seed is a number the tool gives, never a file
                    f = self.word(tok, plan)
                    if f.resolve() in outputs:
                        continue
                    # a word that reads a setting of the method is bound when it names a file, as the same word written out would be
                    # (factory version 0.52.0): the values are bound below, and a file one names is bound by its bytes
                    rooted = tok.startswith("{") and not tok.startswith(("{study}", "{method."))
                    # a file is bound; a path under one of the plan's roots that does not exist is bound as missing,
                    # so the identity never changes silently with what happens to be checked out
                    if f.is_file() or (rooted and not f.exists()):
                        tokens.append(tok)
        out = {c: sha_file(self.word(c, plan)) for c in tokens}
        # the code that evaluates the rules is registered with them: this file, and the sandbox it runs every command through
        out["(the study tool)"] = f"{sha_file(TOOL)}+sandbox:{sha_file(SANDBOX)}"
        if self.reads_method_settings(plan):  # the method's settings a command reads, bound like its code: a change moves the tests and the registration
            values = self.method_settings()
            out[METHOD_SETTINGS_KEY] = sha_text(json.dumps({n: values.get(n) for n in self.method_names(plan)}, sort_keys=True))
        if uses_uv(plan):
            for key, sha in self.uv_picks_up().items():
                out.setdefault(key, sha)
        for c in tokens:
            folder = self.word(c, plan).resolve().parent
            prefix = c.rsplit("/", 1)[0] if "/" in c else "{study}"
            for rel, sha in self.importable(folder).items():
                out.setdefault(f"{prefix}/{rel}", sha)
        return out

    def path(self, rel: str) -> Path:
        return self.d / rel

    def inside(self, rel) -> bool:
        return (isinstance(rel, str) and bool(rel) and (self.d / rel).resolve().is_relative_to(self.d)
                and (self.d / rel).resolve() != self.d)

    def listing(self) -> dict:
        """Every file in the study directory with its checksum, the study log apart (the tool itself adds to it)."""
        out = {}
        for base, dirs, files in os.walk(self.d):
            dirs.sort()
            for name in sorted(files):
                p = Path(base) / name
                rel = p.relative_to(self.d).as_posix()
                if rel != self.log.name:
                    out[rel] = sha_file(p)
        return out

    def allowed(self, plan: dict | None, test: str) -> int:
        return 1  # one unblinding of each held-out test; more needs sequential inference, which is not built


METHOD_SETTINGS_KEY = "(the method's settings)"


class MethodSettings:
    """The method's settings as a plan's command reads them, `{method.NAME}`; a name no layer sets is a KeyError, said as a refusal."""

    def __init__(self, values: dict):
        self._values = dict(values)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        if name not in self._values:
            raise KeyError(f"method.{name}")
        v = self._values[name]
        return ("true" if v else "false") if isinstance(v, bool) else v


def same_code(a: dict | None, b: dict | None, tool_too: bool = True) -> bool:
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False
    if tool_too:
        return a == b
    return {k: v for k, v in a.items() if k != "(the study tool)"} == {k: v for k, v in b.items() if k != "(the study tool)"}


def code_difference(registered: dict, here: dict) -> list:
    """Which bound things differ between two identities, the study tool apart."""
    keys = sorted((set(registered) | set(here)) - {"(the study tool)"})
    out = []
    for k in keys:
        if k not in here:
            out.append(f"{k} (bound at the registration, not here now)")
        elif k not in registered:
            out.append(f"{k} (new since the registration)")
        elif registered[k] != here[k]:
            out.append(f"{k} (changed)" if here[k] else f"{k} (missing)")
    return out


def env_stamp(study: Study | None = None, plan: dict | None = None) -> dict:
    """Where a run happened: the interpreter, the machine, the user, and for every root the plan names the
    commit it is checked out at and whether its work tree was clean."""
    try:
        user = getpass.getuser()
    except (KeyError, OSError):
        user = None
    stamp = {"python": platform.python_version(), "platform": sys.platform, "host": platform.node() or None, "user": user}
    if study is not None:
        roots = plan.get("roots") if isinstance(plan, dict) and isinstance(plan.get("roots"), dict) else {}
        stamp["roots"] = {str(k): repository_state((study.d / str(v)).resolve()) for k, v in roots.items()}
        stamp["roots"]["(the study)"] = repository_state(study.d)
    return stamp
