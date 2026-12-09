# Part of tools/sf.py: the plan check, the outputs a plan declares, and the record of what has been unblinded. Not a tool and not a module of its own: sf.py runs this file from its source
# text in its own globals at the place it stood (`_part("plan")`), so every name here is the tool's and the tool's are its.

# ---- the plan check -------------------------------------------------------
def condition_problem(c) -> str | None:
    """What is wrong with one condition, or None."""
    if not isinstance(c, dict):
        return "is not a mapping"
    extra = sorted(set(map(str, c)) - {"field", "op", "value"})
    if extra:
        return f"has the unknown key `{extra[0]}`"
    if not isinstance(c.get("field"), str) or not c["field"]:
        return "needs `field`, a dotted path into the output record such as gain.ci_low"
    if c.get("op") not in OPS:
        return f"needs `op`, one of {', '.join(OPS)}"
    if not is_num(c.get("value")):
        return "needs `value`, a finite number"
    return None


def conds_problem(conds) -> str | None:
    if not isinstance(conds, list) or not conds:
        return "is a list of one or more conditions"
    for i, c in enumerate(conds):
        why = condition_problem(c)
        if why:
            return f"[{i}] {why}"
    return None


def conds_ok(conds) -> bool:
    return conds_problem(conds) is None


CONDITION = "a condition is {field: a.dotted.path, op: one of >= <= > < ==, value: a number}"


def cannot_fail(c: dict) -> bool:
    """A criterion on a rate between 0 and 1 that every such rate meets: it could not fail, so it shows nothing."""
    if c["op"] == "==":
        return False
    return OPS[c["op"]](0.0, float(c["value"])) and OPS[c["op"]](1.0, float(c["value"]))


def rule_as_tested(r: dict) -> dict:
    """The part of a rule that the simulation study must have exercised,
    in a form that compares equal whether it came from YAML or from a JSON
    output record."""
    return json.loads(json.dumps({"supported_if": r["supported_if"], "refuted_if": r["refuted_if"]}))


def launch(argv: list) -> tuple:
    """Read a command as a launcher the tool knows and the script it runs: (launcher, the script word), or
    (None, why it cannot be read that way). This is a positive rule. A command the tool cannot take apart
    like this is refused, whatever its program is, because a script named inside some other program's
    arguments (a shell string, `env`, `perl -e`) is a script the registration would never see."""
    words = [str(w) for w in argv]
    if words[0] == "{python}":
        if len(words) < 2 or words[1].startswith("-"):
            return None, ("`{python}` is followed directly by the script file; it takes no options here, so not -m or -c, "
                          "which name no file")
        return "{python}", words[1]
    if words[:2] == ["uv", "run"]:
        i, as_script = 2, False
        while i < len(words) and words[i].startswith("-"):
            w = words[i]
            if w in UV_RUN_FLAGS:
                as_script, i = as_script or w == "--script", i + 1
            elif w in UV_RUN_VALUED or ("=" in w and w.split("=", 1)[0] in UV_RUN_VALUED):
                value = w.split("=", 1)[1] if "=" in w else (words[i + 1] if i + 1 < len(words) else "")
                if not UV_VERSION.match(value):
                    return None, (f"`{w.split('=', 1)[0]} {value}` does not name a Python version (such as 3.12): the path of "
                                  "an interpreter is not taken, because an interpreter is a program the registration would not bind")
                i += 1 if "=" in w else 2
            else:
                return None, f"`{w}` is not an option `uv run` may take in a plan"
        if i >= len(words):
            return None, "`uv run` is followed by a script file"
        if not as_script and not words[i].endswith(".py"):
            return None, (f"`uv run {words[i]}` would run a program of that name, not a script: `uv run` is followed by "
                          "a script file whose name ends in .py (or by --script and the file)")
        return "uv run", words[i]
    return None, f"`{words[0]}` is not a launcher the study tool knows"


def uses_uv(plan: dict) -> bool:
    return any(launch(argv)[0] == "uv run" for _, argv in Study.commands(plan))


def environment_problems(study: Study, plan: dict, registration: dict) -> list:
    """Virtual environment folders `uv run` would use now that the registration did not record, or recorded with
    another checksum. One the registration recorded that is gone now is not a problem."""
    if not uses_uv(plan):
        return []
    at_registration = registration["data"].get("uv_environments") or {}
    return [f"{key} ({'changed' if key in at_registration else 'new'} since the registration)"
            for key, sha in study.uv_environments().items() if at_registration.get(key) != sha]


def command_problem(argv: list) -> str | None:
    """Why a command cannot be read as a launcher and a script, or None."""
    launcher, script = launch(argv)
    if launcher is None:
        return (f"{script}. A command is {LAUNCHERS}, then the script's own arguments. Put the step in a script and "
                "name the script, so the registration can bind it")
    return None


def is_argv(v) -> bool:
    return isinstance(v, list) and bool(v) and all(isinstance(w, (str, int, float)) and not isinstance(w, bool) for w in v)


def is_text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def pair_ok(v) -> bool:
    if isinstance(v, dict):
        return bool(v) and all(isinstance(x, (str, int, float)) and not isinstance(x, bool) and str(x).strip() for x in v.values())
    return isinstance(v, (str, int)) and not isinstance(v, bool) and bool(str(v).strip())


def passes_problems(where: str, step: dict) -> list:
    """`passes_environment`: the names of environment variables a step's commands are given beside the tool's
    own short list. Names only; a PYTHON or SF_ name is never passed."""
    names = step.get("passes_environment")
    if names is None:
        return []
    if not (isinstance(names, list) and names and all(isinstance(n, str) and ENV_NAME.match(n) for n in names)):
        return [f"`{where}.passes_environment`: a list of environment variable names (such as [EARTHDATA_TOKEN]) that "
                "this step's commands are given beside the short list every command gets; names only, never values"]
    bad = [n for n in names if n.upper().startswith(("PYTHON", "SF_"))]
    if bad:
        return [f"`{where}.passes_environment`: {', '.join(bad)} cannot be passed: a name that starts with PYTHON or SF_ "
                "never reaches a command"]
    return []


def unknown_keys(where: str, obj: dict, allowed: tuple) -> list:
    return [f"`{where}{k}`: not a key the study tool knows here (it knows: {', '.join(allowed)})"
            for k in sorted(set(map(str, obj)) - set(allowed))]


def subject_and_window(where: str, spec: dict, required: bool) -> list:
    p = []
    if "pair" in spec or required:
        if not pair_ok(spec.get("pair")):
            p.append(f"`{where}pair`: say what was held out (the subject), as text or as a mapping such as "
                     "{site: \"HARBOUR-1\", sensor: \"B\"}. The record of what has been unblinded matches "
                     "studies by it, and the tool never uses the study's id in its place")
    if "window" in spec or required:
        if window_of(spec.get("window")) is None:
            p.append(f"`{where}window`: a mapping with exactly `start` and `end`, each a date written YYYY-MM-DD, start "
                     "not after end (for example {start: \"2025-04-28\", end: \"2026-04-27\"}); text such as "
                     "\"2025 through 2026\" cannot be compared with another study's window")
    return p


def promoted_method_of(f: Path) -> Path | None:
    """The folder of a promoted method a file belongs to: the nearest folder above it, up to five levels, that holds a method.json
    (explore.py promote writes it). A method.json that cannot be read counts as a promotion, so a broken one is not a way round."""
    for d in [f.parent, *f.parents][:6]:
        m = d / "method.json"
        if m.is_file():
            try:
                return d if json.loads(m.read_text()).get("promoted") is not False else None
            except (OSError, ValueError, AttributeError):
                return d
    return None


def promoted_in(study: Study, plan: dict) -> dict:
    """{the folder of each promoted method the plan's bound code belongs to: the ids of the dry runs that run its simulation study}."""
    used = {}
    for word in study.code_hashes(plan):
        if word.startswith("("):
            continue
        with contextlib.suppress(Refused, OSError, ValueError):
            f = study.word(word, plan).resolve()
            m = promoted_method_of(f) if f.is_file() else None
            if m:
                used.setdefault(m, [])
    for reh in plan.get("dry_runs") or []:
        for st in reh.get("steps") or []:
            launcher, script = launch(st)
            with contextlib.suppress(Refused, OSError, ValueError):
                f = study.word(script, plan).resolve() if launcher else None
                if f is not None and f.name == "simulation_study.py" and f.parent in used and reh["id"] not in used[f.parent]:
                    used[f.parent].append(reh["id"])
    return used


def promoted_problems(study: Study, plan: dict) -> list:
    """A plan that uses a promoted method runs that method's own simulation study as a dry run, in this study."""
    return [f"the plan uses the promoted method `{m.name}` ({m}); a "
            f"promoted method is used only once its own simulation study pass in "
            f"this study: add a dry run whose step runs `{m / 'simulation_study.py'}`" for m, rehs in promoted_in(study, plan).items() if not rehs]


def promoted_untested(study: Study, plan: dict, but: str | None = None) -> list:
    """The promoted methods the plan uses whose simulation study have not passed in this study on exactly this plan and code."""
    code, psha, out = study.code_hashes(plan), study.plan_sha(), []
    for m, rehs in promoted_in(study, plan).items():
        if but in rehs:
            continue
        ok = any((lambda e: e and e["data"]["exit"] == 0 and e["data"]["plan_sha"] == psha and e["data"]["code"] == code)(study.last("dry-run.run", id=r))
                 for r in rehs)
        if not ok:
            out.append(f"`{m.name}` (run `sf.py dry-run --id {rehs[0] if rehs else '<its dry run>'}` first)")
    return out


def check_plan(plan, study: Study | None = None) -> list:
    """The plan check: is the analysis plan complete and well formed enough to be registered? Every message names
    the key and what it accepts."""
    try:
        problems = _check_plan(plan, study)
        return problems or (promoted_problems(study, plan) if study is not None else [])
    except Refused as r:
        return [str(r)]
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        # a shape none of the checks below foresaw is still a refusal in plain words, never a Python error
        return ["the analysis plan has a value of a kind the plan check could not read; compare it, key by key, "
                "with factory/templates/analysis-plan.yaml"]


def _check_plan(plan, study: Study | None) -> list:
    if not isinstance(plan, dict):
        return ["the analysis plan is a mapping of keys (see factory/templates/analysis-plan.yaml)"]
    p = unknown_keys("", plan, PLAN_KEYS)
    needs = dict(PLAN_NEEDS)
    if is_estimate(plan):  # an estimate registered in advance reports a value and its interval, and has no decision rules
        needs.pop("rules")
        needs["estimates"] = "a list of the estimates registered in advance, each with its interval and that interval's level"
        if "rules" in plan:
            p.append("`rules`: a plan of kind `estimate` gives no verdict, so it has no decision rules; it reports `estimates`")
    elif "estimates" in plan:
        p.append("`estimates`: belongs to a plan of `study_kind: estimate`, which reports an estimate and its interval with no verdict; "
                 "a plan that decides has `rules`")
    p += [f"missing `{k}`: {needs[k]}" for k in needs if not plan.get(k)]
    if p:
        return p
    if not is_text(plan["question"]) or not plan["question"].strip().endswith("?"):
        p.append("`question`: the question is not a question (it is one sentence of text ending in a question mark)")
    p += headline_problems(plan, study)
    p += model_knows_problems(plan, study)
    if "published" in plan:  # what is published that bears on the question, each work an entry of the study's library (0.53.0); missing is said in the registration request
        p += plan_published_problems(plan["published"], study)
    if "rivals" in plan:  # the explanations still in play, each with the range it predicts or kept as words (0.60.0, tools/parts/sf/rivals.py)
        p += rival_problems(plan["rivals"], plan, study)
    if "design" in plan or "design_parts" in plan:  # the study's design, as data (0.61.0, tools/parts/sf/designs.py); a plan of none is as before
        p += design_plan_problems(plan, study)
        p += validation_plan_problems(plan, study)  # the validation design (0.61.0, tools/parts/sf/validation.py): what its form cannot say
        p += forecast_plan_problems(plan, study)  # the forecast design (0.62.0, tools/parts/sf/forecast.py): what does not move with the calendar
    if plan.get("study_kind", "confirmatory") not in STUDY_KINDS:
        p.append(f"`study_kind`: one of {', '.join(STUDY_KINDS)} (left out, it is confirmatory)")
    shapes = (("data", dict, "a mapping with `working` and `held_out`"), ("tests", dict, "a mapping of test names"),
              ("estimates", list, "a list of estimates") if is_estimate(plan) else ("rules", list, "a list of decision rules"),
              ("code", list, "a list of file paths"))
    bad = [f"`{k}`: {what}" for k, kind, what in shapes if not isinstance(plan[k], kind)]
    if bad:
        return p + bad
    if not all(isinstance(c, str) and c for c in plan["code"]):
        p.append("`code`: a list of file paths, each as text (a relative path is read from the study directory)")
    roots = plan.get("roots", {})
    if not isinstance(roots, dict) or not all(isinstance(k, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k)
                                              and k not in ("study", "python", "seed") and isinstance(v, str) for k, v in roots.items()):
        return p + ["`roots`: a mapping from a short name to a path relative to the study directory, such as "
                    "{kit: ../..}; the names `study`, `python` and `seed` are the tool's own"]

    # what is working data and what is held out
    data = plan["data"]
    p += unknown_keys("data.", data, DATA_KEYS)
    if not data.get("working"):
        p.append("`data.working`: missing; say what was already seen (everything looked at so far is working data)")
    held = data.get("held_out")
    if not isinstance(held, dict):
        return p + ["`data.held_out`: a mapping with `pair`, `window`, `withheld_values` and `path`"]
    p += unknown_keys("data.held_out.", held, HELD_OUT_KEYS)
    p += subject_and_window("data.held_out.", held, required=True)
    if not held.get("withheld_values"):
        p.append("`data.held_out.withheld_values`: missing; list the values nobody reads before the unblinding")
    if not is_text(held.get("path")):
        p.append("`data.held_out.path`: missing; the path inside the study where the access gate puts the held-out data")
    if "held_out_data" in held:
        if not is_text(held["held_out_data"]):
            p.append("`data.held_out.held_out_data`: the path, from the study directory, of the proposal `tools/held_out.py propose` wrote")
        elif study is not None:
            try:
                held_out_tool().load(study.d / held["held_out_data"])
            except held_out_tool().Refused as r:
                p.append(f"`data.held_out.held_out_data`: {r}")

    # unblindings allowed
    b = plan["unblindings_allowed"]
    for v in (b.values() if isinstance(b, dict) else [b]):
        if not (isinstance(v, int) and not isinstance(v, bool) and v >= 1):
            p.append("`unblindings_allowed`: its values are whole numbers of unblindings, and the only one accepted is 1")
        elif v > 1:
            p.append(f"`unblindings_allowed`: {v} is refused. Held-out data is unblinded once: a second unblinding of the same data "
                     "needs sequential inference, which this tool does not have. Write 1")
    if isinstance(b, dict) and not set(b) <= set(HELD_OUT_TESTS):
        p.append(f"`unblindings_allowed`: keyed by held-out test, one of {', '.join(HELD_OUT_TESTS)}")

    # the tests
    tests = plan["tests"]
    for t, spec in tests.items():
        if t not in FREE_TESTS + HELD_OUT_TESTS:
            p.append(f"`tests.{t}`: `{t}` is not a test this study tool runs (it runs: {', '.join(FREE_TESTS + HELD_OUT_TESTS)})")
            continue
        if not isinstance(spec, dict):
            p.append(f"`tests.{t}`: test {t} needs a command (argv list) and an output record path, written as a mapping with "
                     "`command` and `output record`" + (" and `fetch`" if t in HELD_OUT_TESTS else ""))
            continue
        p += unknown_keys(f"tests.{t}.", spec, TEST_KEYS)
        if not is_argv(spec.get("command")) or not is_text(spec.get("output_record")):
            p.append(f"`tests.{t}`: test {t} needs a command (argv list: a list of words, the program first) and a "
                     "output record path (`output record`, a path inside the study)")
        if t in HELD_OUT_TESTS:
            if not is_argv(spec.get("fetch")):
                p.append(f"`tests.{t}.fetch`: test {t} needs a fetch (argv list): the access gate fetches held-out data, nobody else")
            if "data" in spec and not is_text(spec["data"]):
                p.append(f"`tests.{t}.data`: a path inside the study, where this test's fetch puts its data")
            p += subject_and_window(f"tests.{t}.", spec, required=False)
        else:
            if "fetch" in spec:
                p.append(f"`tests.{t}.fetch`: test {t} runs before the registration and fetches nothing")
            for k in ("data", "window", "pair"):
                if k in spec:
                    p.append(f"`tests.{t}.{k}`: belongs only to a test on held-out data; files a test writes for itself "
                             "go in `writes`")
        if "writes" in spec and not (isinstance(spec["writes"], list) and all(is_text(w) for w in spec["writes"])):
            p.append(f"`tests.{t}.writes`: a list of paths inside the study that this test's own commands write")
        p += figures_problems(f"tests.{t}", spec)
        p += passes_problems(f"tests.{t}", spec)
    p += [f"`tests.{t}`: test {t} is not in the plan" for t in ("simulation-study", "working-data", "held-out") if t not in tests]

    # the dry runs
    dry_runs = plan.get("dry_runs") or []
    if not isinstance(dry_runs, list):
        return p + ["`dry runs`: a list; each dry run needs an id and steps (a list of argv lists)"]
    seen = set()
    for i, reh in enumerate(dry_runs):
        ok = (isinstance(reh, dict) and is_text(reh.get("id")) and isinstance(reh.get("steps"), list) and reh["steps"]
              and all(is_argv(st) for st in reh["steps"]))
        if not ok:
            p.append(f"`dry_runs[{i}]`: each dry run needs an id and steps (a list of argv lists)")
            continue
        p += unknown_keys(f"dry_runs[{reh['id']}].", reh, DRY_RUN_KEYS)
        if reh["id"] in seen:
            p.append(f"`dry_runs[{reh['id']}].id`: two dry runs share this id")
        seen.add(reh["id"])
        if "output_record" in reh and not is_text(reh["output_record"]):
            p.append(f"`dry_runs[{reh['id']}].output_record`: a path inside the study")
        if "writes" in reh and not (isinstance(reh["writes"], list) and all(is_text(w) for w in reh["writes"])):
            p.append(f"`dry_runs[{reh['id']}].writes`: a list of paths inside the study that this dry run's own steps write")
        p += figures_problems(f"dry_runs[{reh['id']}]", reh)
        if "needs" in reh and not (isinstance(reh["needs"], list) and reh["needs"] and all(is_text(w) for w in reh["needs"])):
            p.append(f"`dry_runs[{reh['id']}].needs`: a list of files that must exist for this dry run to pass "
                     "(the tool itself looks for them and binds them)")
        p += passes_problems(f"dry_runs[{reh['id']}]", reh)
    if p:
        return p

    # commands: a launcher the tool knows, a script that is a file, and every placeholder defined
    for where, argv in Study.commands(plan):
        why = command_problem(argv)
        if why:
            p.append(f"`{where}`: {why}")
        if study:
            undefined = False
            for w in argv:
                try:
                    study.expand(w, plan)
                except Refused as r:
                    undefined = True
                    p.append(f"`{where}`: {r}")
            if not why and not undefined:
                script = launch(argv)[1]
                if not study.word(script, plan).is_file():
                    p.append(f"`{where}`: its script `{script}` is not a file (the tool looked for {study.word(script, plan)}). "
                             "A command's script has to exist: it is what the registration binds")
                elif launch(argv)[0] == "{python}":
                    missing = common.missing_under_tool_python(study.word(script, plan))
                    if missing:
                        p.append(f"`{where}`: " + common.tool_python_words(script, missing))
    if study:
        for c in plan["code"]:
            try:
                study.expand(c, plan)
            except Refused as r:
                p.append(f"`code`: {r}")
    if study and not p:
        p += output_problems(plan, study)
        p += tools_named_problems(study, plan)
        p += randomness_problems(study, plan)

    if is_estimate(plan):
        return p + estimates_problems(plan["estimates"])
    # the decision rules
    rules = plan["rules"]
    ids = [r.get("id") if isinstance(r, dict) else None for r in rules]
    if not rules or None in ids or not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids):
        p.append("`rules`: every rule needs its own id (each rule is a mapping with `id`, `role`, `supported_if`, "
                 "`refuted_if` and `power_evidence`)")
        return p
    for r in rules:
        p += unknown_keys(f"rules[{r['id']}].", r, RULE_KEYS)
        if "role" in r and r["role"] not in ROLES:
            p.append(f"`rules[{r['id']}].role`: one of {', '.join(ROLES)}")
    if not any(r.get("role") == "primary" for r in rules):
        p.append("`rules`: no primary rule (give one rule `role: primary`; the others are `role: secondary`)")
    for r in rules:
        rid = r["id"]
        why = conds_problem(r.get("supported_if"))
        ref = r.get("refuted_if")
        ref_why = None
        if not isinstance(ref, list) or not ref:
            ref_why = "is a list of one or more groups of conditions (any one group refutes)"
        else:
            for i, g in enumerate(ref):
                gw = conds_problem(g)
                if gw:
                    ref_why = f"[{i}] {gw}; each group is itself a list of conditions"
                    break
        if why or ref_why:
            where = f"`rules[{rid}].supported_if` {why}" if why else f"`rules[{rid}].refuted_if` {ref_why}"
            p.append(f"rule {rid}: needs supported_if (conditions, all of which must hold) and refuted_if (a list of "
                     f"condition groups); {CONDITION}. Here {where} (a rule that cannot be refuted is not a rule)")
        p += evidence_problems(rid, r.get("power_evidence"))
    return p


# ---- randomness in the simulation study (factory version 0.45.0) ------------
# The simulation study are a simulation: the rates they report decide the registration, so a re-run on the same code and plan
# must give the same rates. The tool gives each study one seed, drawn at the first run of its simulation study and
# recorded (`{seed}` in a command), and the plan check reads the Python files of those tests for randomness drawn without
# it: from the operating system's entropy, from a generator made with no seed, or from the shared generator of `random` or
# NumPy when nothing in the file seeds it. A line that draws on purpose and changes no rate (the order the work is done in,
# a temporary file's name) carries UNSEEDED_MARK and its reason, and the registration request lists every such line. What the
# reading cannot see (a draw hidden behind getattr, a module loaded by path, another language) the re-run check catches
# when the tests run twice: the same code, plan and seed giving other rates fails the run.
UNSEEDED_MARK = "# unseeded on purpose:"
GENERATOR_MAKERS = ("Random", "default_rng", "RandomState", "SeedSequence", "PCG64", "PCG64DXSM", "Philox", "SFC64", "MT19937")
RANDOM_MODULES = ("random", "numpy.random")
ENTROPY = ("os.urandom", "os.getrandom", "random.SystemRandom", "uuid.uuid1", "uuid.uuid4")


def _dotted(node, names: dict) -> str | None:
    """The dotted name a call's function is, with the file's import names resolved (np.random.normal -> numpy.random.normal)."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    head = names.get(node.id)
    return ".".join([head] + parts[::-1]) if head else None


def randomness_in(path: Path) -> dict:
    """What one Python file draws: {"problems": [(line, words)], "uses": bool, "marked": [(line, reason)], "imports": [names]}.
    `uses` is whether it draws any randomness that is not marked (a seeded generator counts: it should be the tool's seed)."""
    out = {"problems": [], "uses": False, "marked": [], "imports": []}
    try:
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text)
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
        return out
    lines = text.splitlines()
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for al in node.names:
                if al.asname:
                    names[al.asname] = al.name  # import numpy.random as npr: npr is numpy.random
                else:
                    names[al.name.split(".")[0]] = al.name.split(".")[0]  # import numpy.random: the name bound is numpy
                out["imports"].append(al.name)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            out["imports"].append(node.module)
            for al in node.names:
                names[al.asname or al.name] = f"{node.module}.{al.name}"
    seeded_globally, global_draws = set(), []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        q = _dotted(node.func, names)
        if not q:
            continue
        module, _, last = q.rpartition(".")
        span = lines[node.lineno - 1:(getattr(node, "end_lineno", None) or node.lineno)]
        mark = next((ln.split(UNSEEDED_MARK, 1)[1].strip() for ln in span if UNSEEDED_MARK in ln), None)
        given = bool(node.args or node.keywords)
        if q.startswith("secrets.") or q in ENTROPY:
            kind = "entropy"
        elif module in RANDOM_MODULES and last in GENERATOR_MAKERS:
            kind = "seeded" if given else "unseeded"
        elif module in RANDOM_MODULES and last == "seed":
            if given:
                seeded_globally.add(module)
                kind = "seeded"
            else:
                kind = "unseeded"
        elif module in RANDOM_MODULES and last not in ("Generator", "BitGenerator"):
            kind = "global"
        else:
            continue
        if mark is not None and len(mark.split()) >= 3:
            out["marked"].append((node.lineno, mark))
            continue
        out["uses"] = True
        if kind == "entropy":
            out["problems"].append((node.lineno, f"`{q}` draws from the operating system's entropy"))
        elif kind == "unseeded":
            out["problems"].append((node.lineno, f"`{q}()` is given no seed, so it takes one from the operating system"))
        elif kind == "global":
            global_draws.append((node.lineno, q, module))
    for line, q, module in global_draws:
        if module not in seeded_globally:
            out["problems"].append((line, f"`{q}` draws from the shared generator of `{module}`, which nothing in this file seeds"))
    out["problems"].sort()
    return out


def simulation_files(study: Study, plan: dict) -> list:
    """The Python files of the simulation study, as (the word the plan uses, the path): the command's script, every other
    word of the command that names a .py file, and the modules of the same folder each of them imports, all the way down."""
    spec = (plan.get("tests") or {}).get("simulation-study") or {}
    argv = spec.get("command") if isinstance(spec, dict) else None
    if not is_argv(argv) or launch(argv)[0] is None:
        return []
    todo, seen, out = [], set(), []
    for w in [launch(argv)[1], *argv]:
        w = str(w)
        if w.endswith(".py") and "{seed}" not in w:
            try:
                todo.append((w, study.word(w, plan)))
            except Refused:
                pass
    while todo:
        word, f = todo.pop(0)
        if not f.is_file() or f.resolve() in seen:
            continue
        seen.add(f.resolve())
        out.append((word, f))
        prefix = word.rsplit("/", 1)[0] + "/" if "/" in word else ""
        for name in randomness_in(f)["imports"]:
            sibling = f.parent / (name.split(".")[0] + ".py")
            if sibling.is_file():
                todo.append((prefix + sibling.name, sibling))
    return out


def randomness_problems(study: Study, plan: dict) -> list:
    """The plan check's word on randomness in the simulation study: each draw without the tool's seed, by file and line, and a
    command that does not pass `{seed}` to files that draw at all."""
    p, users = [], []
    for word, f in simulation_files(study, plan):
        got = randomness_in(f)
        if got["uses"]:
            users.append(word)
        for line, what in got["problems"]:
            p.append(f"`tests.simulation-study`: {word}, line {line}: {what}, so a re-run of the simulation would give other rates. Draw "
                     "from a generator made from the seed the tool gives (`{seed}` in the command); a line that changes no rate (the order "
                     f"of the work, a file's name) is marked `{UNSEEDED_MARK} <why>`, and the registration request lists it")
    argv = ((plan.get("tests") or {}).get("simulation-study") or {}).get("command") or []
    if users and not any("{seed}" in str(w) for w in argv):
        p.append(f"`tests.simulation-study.command`: {', '.join(users)} draw(s) randomness, and the command does not pass the seed the tool "
                 "gives: add it, for example `--seed`, `{seed}`. The tool draws one seed for the study at the first run, records it, and "
                 "gives it to every run, so a re-run on the same code and plan gives the same rates")
    return p


def unseeded_on_purpose(study: Study, plan: dict) -> list:
    """The lines of the simulation study marked as drawing on purpose without the seed: (word, line, reason)."""
    return [(word, line, why) for word, f in simulation_files(study, plan) for line, why in randomness_in(f)["marked"]]


def output_problems(plan: dict, study: Study) -> list:
    """The paths a plan says its steps write: inside the study, each written by one step only, none of them a file
    the tool or people write, and the held-out data path named by its own fetch."""
    p = []
    held = plan["data"]["held_out"]
    claimed = {}

    def claim(rel, where):
        if not study.inside(rel):
            p.append(f"`{rel}` must be a path inside the study (`{where}`)")
            return
        r = (study.d / rel).resolve()
        top = r.relative_to(study.d).parts
        if r.relative_to(study.d).as_posix() in PROTECTED or top[0] in PROTECTED_FOLDERS:
            p.append(f"`{where}`: `{rel}` is a file the study tool or people write (the study log, the plan, the request, "
                     "notes, verdicts, the finding, the scorecard); a step cannot write there")
        elif r in claimed and not (where.endswith(".data") and claimed[r] == "data.held_out.path"):
            p.append("two tests write the same output record" if where.endswith(".output_record") and claimed[r].endswith(".output_record")
                     else f"`{where}`: `{rel}` is already written by `{claimed[r]}`; each step writes its own files")
        claimed.setdefault(r, where)

    claim(held["path"], "data.held_out.path")
    for t, spec in plan["tests"].items():
        claim(spec["output_record"], f"tests.{t}.output_record")
        if spec.get("data"):
            claim(spec["data"], f"tests.{t}.data")
        for w in spec.get("writes") or []:
            claim(w, f"tests.{t}.writes")
        for fig in figures_declared(spec):
            claim(fig["file"], f"tests.{t}.figures")
    for reh in plan.get("dry_runs") or []:
        if reh.get("output_record"):
            claim(reh["output_record"], f"dry_runs[{reh['id']}].output_record")
        for w in reh.get("writes") or []:
            claim(w, f"dry_runs[{reh['id']}].writes")
        for fig in figures_declared(reh):
            claim(fig["file"], f"dry_runs[{reh['id']}].figures")
    held_out_paths = [plan["tests"][t].get("data") or held["path"] for t in HELD_OUT_TESTS if t in plan["tests"]]
    if len(held_out_paths) == 2 and (study.d / held_out_paths[0]).resolve() == (study.d / held_out_paths[1]).resolve():
        p.append("`tests.independent-site.data`: the two tests on held-out data would write the same data file; give the "
                 "repeat at an independent site its own `data` path, and name it in its fetch command")
    code = {study.word(c, plan).resolve() for c in plan["code"]}
    scripts = {study.word(launch(argv)[1], plan).resolve(): w for w, argv in Study.commands(plan) if launch(argv)[0]}
    for reh in plan.get("dry_runs") or []:
        for n in reh.get("needs") or []:
            code.add(study.word(n, plan).resolve())
    for r, where in claimed.items():
        if r in code:
            p.append(f"`{where}`: `{r.relative_to(study.d).as_posix()}` is in the `code` list or under `needs`; a file is "
                     "either registered with the code or something a step writes")
        elif r in scripts:
            p.append(f"`{where}`: `{r.relative_to(study.d).as_posix()}` is the script `{scripts[r]}` runs; a script is registered "
                     "with the code, so no step may write it")
    for t in HELD_OUT_TESTS:
        spec = plan["tests"].get(t)
        if not spec:
            continue
        rel = spec.get("data") or held["path"]
        if not study.inside(rel):
            continue
        target = (study.d / rel).resolve()
        named = False
        for w in spec["fetch"]:
            f = study.word(w, plan).resolve()
            if f == target or (f != study.d and f.is_relative_to(study.d) and target.is_relative_to(f)):
                named = True
        if not named:
            p.append(f"`tests.{t}.fetch`: the fetch command does not name `{rel}`, where the plan says the held-out data "
                     "goes, nor the folder it sits in. Write the path (or its folder) into the fetch command, so the "
                     "data cannot land somewhere the tool is not watching")
    return p


def is_estimate(plan) -> bool:
    """A plan of kind `estimate`: an estimate registered in advance, reported with its interval and no verdict."""
    return isinstance(plan, dict) and plan.get("study_kind") == "estimate"


def items_of(plan) -> list:
    """What the plan reports on: its decision rules, or, for an estimate, its estimates. Each has an `id` and a `role`."""
    v = plan.get("estimates" if is_estimate(plan) else "rules") if isinstance(plan, dict) else None
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def evidence_of(item: dict) -> dict:
    """What the simulation study must have shown of a rule (`power_evidence`) or an estimate (`coverage_evidence`)."""
    return item.get("power_evidence") or item.get("coverage_evidence") or {}


def tested_of(item: dict) -> tuple:
    """(the key, the value) the simulation study's output record echoes for this rule or estimate, in a form that compares equal
    whether it came from YAML or from JSON."""
    if "coverage_evidence" in item:
        return "tested_estimate", json.loads(json.dumps({"estimate": item["estimate"], "interval": item["interval"]}))
    return "tested_rule", rule_as_tested(item)


def level_words(item: dict) -> str:
    return f"{float(item['interval']['level']) * 100:g} percent"


def estimates_problems(estimates: list) -> list:
    """The estimates of a plan of kind `estimate`: each says which output record field is the estimate, which two are its interval and
    at what level, and requires the interval's coverage on the simulation study."""
    p = []
    ids = [e.get("id") if isinstance(e, dict) else None for e in estimates]
    if not estimates or not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids):
        return ["`estimates`: every estimate needs its own id (each is a mapping with `id`, `role`, `estimate`, `interval` and "
                "`coverage_evidence`)"]
    if not any(e.get("role") == "primary" for e in estimates):
        p.append("`estimates`: no primary estimate (give one estimate `role: primary`; the others are `role: secondary`)")
    for e in estimates:
        where = f"estimates[{e['id']}]"
        p += unknown_keys(f"{where}.", e, ESTIMATE_KEYS)
        if "role" in e and e["role"] not in ROLES:
            p.append(f"`{where}.role`: one of {', '.join(ROLES)}")
        if not is_text(e.get("estimate")):
            p.append(f"`{where}.estimate`: the output record field that holds the estimate, a dotted path such as gain.estimate")
        iv = e.get("interval")
        if not isinstance(iv, dict) or set(iv) != set(INTERVAL_KEYS) or not is_text(iv.get("low")) or not is_text(iv.get("high")):
            p.append(f"`{where}.interval`: a mapping of exactly `low` and `high` (the output record fields of the interval, such as gain.ci_low) "
                     "and `level` (such as 0.95)")
        elif not is_num(iv.get("level")) or not 0 < float(iv["level"]) < 1:
            p.append(f"`{where}.interval.level`: the interval's level, a number between 0 and 1 such as 0.95")
        ce = e.get("coverage_evidence")
        if not isinstance(ce, dict):
            p.append(f"`{where}.coverage_evidence`: where the simulation study show the interval covering the value put in: a mapping "
                     f"with `path` (such as estimates.{e['id']}) and `require` (a list of criteria; {CONDITION})")
            continue
        if "waived" in ce:
            p.append(f"`{where}.coverage_evidence.waived`: an estimate's coverage criterion cannot be waived: an interval shown to cover "
                     "the value put in is what makes the estimate worth reporting")
        p += unknown_keys(f"{where}.coverage_evidence.", {k: v for k, v in ce.items() if k != "waived"}, ("path", "require"))
        why = conds_problem(ce.get("require"))
        if not is_text(ce.get("path")) or why:
            p.append(f"`{where}.coverage_evidence`: needs `path` (text, such as estimates.{e['id']}) and `require` (a list of criteria; "
                     f"{CONDITION})" + (f". Here `require` {why}" if why else ""))
            continue
        for c in ce["require"]:
            if cannot_fail(c):
                p.append(f"`{where}.coverage_evidence.require`: `{c['field']} {c['op']} {c['value']}` is a criterion that cannot fail "
                         "(every rate between 0 and 1 meets it), so it shows nothing; set a value the simulation study could miss")
        for name, (direction, meaning) in ESTIMATE_CRITERIA.items():
            mine = [c for c in ce["require"] if c["field"] == name]
            if not mine:
                p.append(f"`{where}.coverage_evidence.require`: the required criterion `{name}` is missing ({meaning}; {direction} some value)")
            elif not any(c["op"] in DIRECTION_OPS[direction] for c in mine):
                p.append(f"`{where}.coverage_evidence.require`: `{name}` is {meaning}, so its criterion is {direction} a value "
                         f"(op {' or '.join(DIRECTION_OPS[direction])})")
    return p


def evidence_problems(rid: str, pe) -> list:
    """A rule's power evidence: where the simulation study's output record reports on it, and the criteria it must meet.
    The tool carries four required criteria; a plan leaves one out only by waiving it with a reason."""
    where = f"rules[{rid}].power_evidence"
    if not isinstance(pe, dict):
        return [f"`{where}`: rule {rid} needs power_evidence (where the simulation study show the rule failing when the "
                "idea is false): a mapping with `path` (where in the simulation study's output record this rule's rates sit, such "
                f"as rules.{rid}) and `require` (a list of criteria; {CONDITION})"]
    p = unknown_keys(f"{where}.", pe, EVIDENCE_KEYS)
    why = conds_problem(pe.get("require"))
    if not is_text(pe.get("path")) or why:
        p.append(f"`{where}`: rule {rid} needs power_evidence with `path` (text, such as rules.{rid}) and `require` "
                 f"(a list of criteria; {CONDITION})" + (f". Here `require` {why}" if why else ""))
        return p
    waived = pe.get("waived") or []
    ok = isinstance(waived, list) and all(isinstance(w, dict) and set(w) == {"criterion", "reason"}
                                          and w["criterion"] in REQUIRED_CRITERIA and is_text(w["reason"])
                                          and len(w["reason"].strip()) >= 20 for w in waived)
    if not ok:
        p.append(f"`{where}.waived`: a list of {{criterion: one of {', '.join(REQUIRED_CRITERIA)}, reason: a sentence "
                 "saying why this rule cannot be held to it}")
        return p
    waived_names = {w["criterion"] for w in waived}
    for name in sorted(waived_names & set(NEVER_WAIVED)):
        p.append(f"`{where}.waived`: `{name}` cannot be waived. A rule has a refutation, and this criterion is what shows the "
                 "rule can refute when the idea is false; without it the rule has not been shown able to fail. Put it "
                 "under `require` with a value the simulation study could miss")
    for c in pe["require"]:
        if cannot_fail(c):
            p.append(f"`{where}.require`: `{c['field']} {c['op']} {c['value']}` is a criterion that cannot fail (every rate "
                     "between 0 and 1 meets it), so it shows nothing; set a value the simulation study could miss")
    for name, (direction, meaning) in REQUIRED_CRITERIA.items():
        mine = [c for c in pe["require"] if c["field"] == name]
        if name in waived_names:
            if mine:
                p.append(f"`{where}`: `{name}` is both required and waived; choose one")
            continue
        if not mine:
            p.append(f"`{where}.require`: the required criterion `{name}` is missing ({meaning}; {direction} some value). "
                     "Add it, or waive it under `waived` with a reason")
        elif not any(c["op"] in DIRECTION_OPS[direction] for c in mine):
            p.append(f"`{where}.require`: `{name}` is {meaning}, so its criterion is {direction} a value "
                     f"(op {' or '.join(DIRECTION_OPS[direction])})")
    return p


# ---- criteria fixed before the simulation (factory version 0.45.0) --------------
def usual_for(plan: dict, study=None) -> dict:
    """The usual value of each required criterion, for this kind of plan: {field: (op, value)}. With a study, as its settings give
    them (`criteria.*`, tools/settings.py: the factory's values are the floors, and a layer may make them stricter), frozen at its
    registration once it is registered; without one, the factory's own (factory version 0.52.0)."""
    base = USUAL_ESTIMATE_CRITERIA if is_estimate(plan) else USUAL_CRITERIA
    if study is None:
        return base
    got = settings_tool().usual_criteria(settings_values(study=study))
    return {k: got[k] for k in base}


def usual_label_of(study, field: str) -> str:
    """Whose the usual value of a criterion is, in words (factory version 0.52.0): "the factory's usual value", "your group's value",
    and so on, by the layer that set it, or set it at the registration."""
    if study is None:
        return "the factory's usual value"
    try:
        return settings_tool().usual_label(settings_resolved(study=study)["keys"].get("criteria." + field))
    except Refused:
        return "the usual value"


def criteria_now(plan: dict) -> dict:
    """The plan's criteria as they stand: its kind and, for each rule or estimate, what it requires and what it waives."""
    items = {}
    for r in items_of(plan):
        pe = evidence_of(r)
        items[r["id"]] = {"require": sorted(({"field": str(c["field"]), "op": str(c["op"]), "value": float(c["value"])} for c in pe.get("require") or []),
                                            key=lambda c: (c["field"], c["op"], c["value"])),
                          "waived": sorted(({"criterion": str(w["criterion"]), "reason": " ".join(str(w["reason"]).split())}
                                            for w in pe.get("waived") or []), key=lambda w: w["criterion"])}
    return {"kind": plan.get("study_kind", "confirmatory"), "items": items}


def criteria_fixed_event(ev: list):
    return next((e for e in ev if e["kind"] == "criteria.fixed"), None)


def criteria_in_force(ev: list) -> dict | None:
    """The criteria as fixed at the first run of the simulation study, with every recorded change applied; None before."""
    fixed = criteria_fixed_event(ev)
    if fixed is None:
        return None
    force = fixed["data"]["criteria"]
    for e in ev:
        if e["kind"] == "criteria.changed":
            force = e["data"]["to"]
    return force


def criterion_text(op: str, value: float) -> str:
    return f"{op} {float(value):g}"


def at_least_as_strict(c: dict, op: str, usual: float) -> bool:
    if op in (">=", ">"):
        return c["op"] in (">=", ">") and float(c["value"]) >= usual
    return c["op"] in ("<=", "<") and float(c["value"]) <= usual


def criteria_differences(plan: dict, ev: list, study=None) -> list:
    """What differs between the plan's criteria and those in force, each {item, field, was, now, usual}: a criterion of a rule or
    estimate that was there when the tests first ran, changed, added, removed or waived; and a rule or estimate added since
    whose required criteria are looser than the factory's usual values. A rule removed, or a plan that became an estimate,
    moves no criterion and is not listed (the registration request says so)."""
    force = criteria_in_force(ev)
    if force is None:
        return []
    now, usual, out = criteria_now(plan), usual_for(plan, study), []

    def said(cs: list, field: str) -> str:
        return " and ".join(criterion_text(c["op"], c["value"]) for c in cs if c["field"] == field) or "not set"

    for iid, mine in sorted(now["items"].items()):
        old = force["items"].get(iid) if force.get("kind") == now["kind"] else None
        if old is None:
            for name, (op, u) in usual.items():
                waived = any(w["criterion"] == name for w in mine["waived"])
                if waived or not any(c["field"] == name and at_least_as_strict(c, op, u) for c in mine["require"]):
                    out.append({"item": iid, "field": name, "was": "not set (added after the tests first ran)",
                                "now": "waived" if waived else said(mine["require"], name), "usual": criterion_text(op, u)})
            continue
        a = {(c["field"], c["op"], c["value"]) for c in old["require"]}
        b = {(c["field"], c["op"], c["value"]) for c in mine["require"]}
        for field in sorted({f for f, _, _ in a ^ b}):
            out.append({"item": iid, "field": field, "was": said(old["require"], field), "now": said(mine["require"], field),
                        "usual": criterion_text(*usual[field]) if field in usual else "none (the plan's own criterion)"})
        wa = {w["criterion"]: w["reason"] for w in old["waived"]}
        wb = {w["criterion"]: w["reason"] for w in mine["waived"]}
        for crit in sorted(set(wa) | set(wb)):
            if wa.get(crit) != wb.get(crit):
                out.append({"item": iid, "field": crit, "was": f"waived: {wa[crit]}" if crit in wa else "not waived",
                            "now": f"waived: {wb[crit]}" if crit in wb else "not waived",
                            "usual": criterion_text(*usual[crit]) if crit in usual else "none"})
    return out


def criteria_problems(plan: dict, ev: list) -> list:
    return criteria_differences(plan, ev)


def group_bound_problems(plan: dict, study=None) -> list:
    """Where the plan's own criteria are looser than its group's values (factory version 0.52.0): a group's usual value of a criterion
    is a bound for its studies, as the floors are; a plan may be stricter, never looser, and may not waive one the group sets."""
    if study is None:
        return []
    try:
        keys = settings_resolved(study=study)["keys"]
    except Refused:
        return []
    out = []
    for r in items_of(plan):
        pe = evidence_of(r)
        waived = {str(w.get("criterion")) for w in pe.get("waived") or [] if isinstance(w, dict)}
        for field, (op, _u) in usual_for(plan).items():
            g = next((s["value"] for s in (keys.get("criteria." + field) or {}).get("set_by", []) if s["layer"] == "group"), None)
            if g is None:
                continue
            side = "at least" if op in (">=", ">") else "at most"
            if field in waived:
                out.append(f"{r['id']} waives {common.rate_name(field)}, which your group sets ({side} {float(g):g})")
            elif not any(at_least_as_strict(c, op, float(g)) for c in pe.get("require") or [] if c.get("field") == field):
                out.append(f"{r['id']}: {common.rate_name(field)} is looser than your group's value, {side} {float(g):g}")
    return out


def refuse_unrecorded_criteria(plan: dict, ev: list, what: str, study=None) -> None:
    """Refuse to go on while the plan's criteria differ from those fixed at the first run of the simulation study and no
    recorded change accounts for it, or are looser than the group's values."""
    bound = group_bound_problems(plan, study)
    if bound:
        raise Refused("the plan's criteria are looser than your group's values, which bind every study of the group (a plan may be "
                      "stricter, never looser; docs/SETTINGS.md): " + "; ".join(bound[:6]) + f". {what}")
    diffs = criteria_differences(plan, ev, study)
    if diffs:
        fixed = criteria_fixed_event(ev)
        raise Refused("the plan's criteria are not those fixed when the simulation study first ran (log event "
                      f"{fixed['seq']}): " + "; ".join(f"{d['item']}: {d['field']} was {d['was']}, is {d['now']}" for d in diffs[:6])
                      + ". Criteria are fixed before the simulation, decision it measures cannot move them. A person who changes one "
                      "after that has the change recorded, with the reason: `sf.py criteria-change --study ... --by ... --reason \"...\"` "
                      "(an agent records it only as the person's word, naming them with `--told-by`), and the registration request shows the "
                      f"usual value, the changed one, when and why, at its top. {what}")


def criteria_changes(ev: list) -> list:
    """Every recorded change of a criterion, in order: (the event, the change)."""
    return [(e, c) for e in ev if e["kind"] == "criteria.changed" for c in e["data"].get("changes") or []]


# ---- the cases each criterion is computed over, fixed with the criteria (factory version 0.56.0) --------------
# A criterion is a rate over some of the simulation study's cases: coverage over every case, or only over those without a warm end, is
# not the same criterion at the same value. The simulation study's output record names, in each rule's or estimate's block, the cases
# each criterion was computed over (`computed_over`: one list for every criterion, or a list for each); the first run that names them
# fixes them, beside the criteria, for every later plan of the study, an estimate included; a later run that computes one over other
# cases fails until a person's change is recorded with `sf.py criteria-change`, with its reason, as for a changed value.
def cases_of_block(block, fields: list) -> tuple:
    """({field: sorted case names}, [fields it names no cases for]) from one evidence block of a simulation study's output record."""
    over = block.get("computed_over") if isinstance(block, dict) else None
    named, unnamed = {}, []
    for f in fields:
        got = over.get(f) if isinstance(over, dict) else over
        if isinstance(got, list) and got and all(is_text(x) for x in got):
            named[f] = sorted({" ".join(str(x).split()) for x in got})
        else:
            unnamed.append(f)
    return named, unnamed


def cases_of_record(plan: dict, known) -> tuple:
    """({item: {field: cases}}, [the item and field of every criterion whose cases the output record does not name]) for the plan's
    required criteria; an item whose block is missing is left to the registration, which says so."""
    cases, unnamed = {}, []
    for r in items_of(plan):
        pe = evidence_of(r)
        try:
            block = dig(known, pe["path"])
        except (KeyError, TypeError):
            continue
        fields = sorted({str(c["field"]) for c in pe.get("require") or [] if isinstance(c, dict) and "field" in c})
        named, lacking = cases_of_block(block, fields)
        if named:
            cases[r["id"]] = named
        unnamed += [(r["id"], f) for f in lacking]
    return cases, unnamed


def item_roles(plan: dict) -> dict:
    """Each rule's or estimate's role (primary, secondary), by id: a new item is held first to the earlier cases of its own role."""
    return {r["id"]: str(r.get("role") or "") for r in items_of(plan)}


ALL_CASES = "(every case of that run, which named none)"  # a first run that names no cases fixes them as all of its own (0.56.0, review M2)


def cases_of_run(e) -> dict:
    """What a run of the simulation study fixed or measured, from its log event: {cases, roles, rates, seq}."""
    d = e["data"]
    return {"cases": d.get("cases") or {}, "roles": d.get("case_roles") or {}, "rates": d.get("rates") or {}, "seq": e["seq"]}


def cases_fixing_run(ev: list):
    """The first run of the simulation study that fixed the cases of its criteria (named them, or named none and so fixed them as all
    of its own cases): the one that fixed them; None before."""
    return next((e for e in ev if e["kind"] == "test.run" and e["data"].get("test") == "simulation-study" and e["data"].get("cases")), None)


def cases_force(ev: list) -> dict | None:
    """The cases in force with what was measured over them: the fixing run's, then each recorded change's; None before any run fixed them."""
    fixing = cases_fixing_run(ev)
    if fixing is None:
        return None
    force = cases_of_run(fixing)
    for e in ev:
        to = e["data"].get("to") if e["kind"] == "criteria.changed" else None
        if e["seq"] > fixing["seq"] and isinstance(to, dict) and to.get("cases"):
            force = {"cases": to["cases"], "roles": to.get("case_roles") or force["roles"], "rates": to.get("case_rates") or {}, "seq": e["seq"]}
    return force


def cases_in_force(ev: list) -> dict | None:
    """The cases each criterion is computed over, as the first run fixed them, with every recorded change; None before."""
    f = cases_force(ev)
    return f["cases"] if f else None


def cases_latest_run(ev: list):
    """The latest run of the simulation study that named the cases of its criteria, whether it passed or not; None when none did."""
    return next((e for e in reversed(ev) if e["kind"] == "test.run" and e["data"].get("test") == "simulation-study" and e["data"].get("cases")), None)


def cases_latest(ev: list) -> dict | None:
    last = cases_latest_run(ev)
    return last["data"]["cases"] if last else None


def cases_in_words(cases: list) -> str:
    if list(cases) == [ALL_CASES]:
        return "every case of the first run, which named none"
    return f"{len(cases)} case{'s' if len(cases) != 1 else ''} (" + "; ".join(f'"{c}"' for c in cases) + ")"


def names_and(names: list) -> str:
    q = [f'"{c}"' for c in names]
    return q[0] if len(q) == 1 else ", ".join(q[:-1]) + " and " + q[-1]


def measured_words(value, need, again: bool = False) -> str:
    """'0.86, short of the at least 0.90 it needs' or '0.92, meeting ...'; empty when nothing was measured."""
    if not is_num(value):
        return ""
    if not need:
        return f"{float(value):.2f}"
    ok = OPS[need["op"]](float(value), float(need["value"]))
    side = "at least" if need["op"] in (">=", ">") else "at most"
    return f"{float(value):.2f}, {'meeting' if ok else 'short of'} " + ("it" if again else f"the {side} {float(need['value']):.2f} it needs")


def case_differences(ev: list, now: dict | None, now_rates: dict | None = None, now_roles: dict | None = None) -> list:
    """Each criterion computed over other cases than those in force, {item, field, against, was, now, usual, cases, measured}. An item
    new since the cases were fixed is held to every earlier item's cases for the same criterion (to those of the earlier items of its
    own role, when there are any): a rule that became an estimate under another id is held to them, whatever else the earlier plan
    held (0.56.0, review M1)."""
    force = cases_force(ev)
    if not force or not now:
        return []
    crit = criteria_in_force(ev) or {"items": {}}
    now_rates, now_roles = now_rates or {}, now_roles or {}
    out = []
    for iid, fields in sorted(now.items()):
        for field, cases in sorted(fields.items()):
            if field in (force["cases"].get(iid) or {}):
                against = [iid]
            else:
                had = [k for k, v in sorted(force["cases"].items()) if isinstance(v, dict) and field in v]
                mine = [k for k in had if force["roles"].get(k) and force["roles"].get(k) == now_roles.get(iid)]
                against = mine or had
            for old_id in against:
                old = force["cases"][old_id][field]
                if sorted(old) == sorted(cases):
                    continue
                need = next((c for c in ((crit["items"].get(old_id) or {}).get("require") or []) if c.get("field") == field), None)
                then = measured_words((force["rates"].get(old_id) or {}).get(field), need)
                now_v = measured_words((now_rates.get(iid) or {}).get(field), need)
                every = list(old) == [ALL_CASES]
                left = [] if every else [c for c in old if c not in cases]
                added = [] if every else [c for c in cases if c not in old]
                out.append({"item": iid, "field": field, "against": old_id,
                            "was": "computed over " + cases_in_words(old) + ("" if old_id == iid else f" for {old_id}") + (f", where it was {then}" if then else ""),
                            "now": "computed over " + cases_in_words(cases) + (", leaving out " + names_and(left) if left else "")
                            + (", adding " + names_and(added) if added else "") + (f", where it is {now_v}" if now_v else ""),
                            "usual": "the cases fixed at the first run",
                            "cases": {"was": sorted(old), "now": sorted(cases), "left_out": left, "added": added},
                            "measured": {"then": (force["rates"].get(old_id) or {}).get(field), "now": (now_rates.get(iid) or {}).get(field),
                                         "needs": need}})
    return out


def cases_change_sentence(c: dict) -> str:
    """A change of the cases a criterion is computed over, in plain words, with what it measured over each set (review L1): a change that
    turned a criterion it failed into one it meets is said so."""
    was, now = c["cases"]["was"], c["cases"]["now"]
    every = list(was) == [ALL_CASES]
    m = c.get("measured") or {}
    then_w, now_w = measured_words(m.get("then"), m.get("needs")), measured_words(m.get("now"), m.get("needs"), again=is_num(m.get("then")))
    against = c.get("against") or c["item"]
    s = (f"The {common.rate_name(c['field'])} criterion of {c['item']} now uses {cases_in_words(now)}, not "
         + ("every case of the first run, which named none" if every else f"the {len(was)} fixed at the first run")
         + ("" if against == c["item"] else f" for {against}") + ("" if every else f" ({'; '.join(chr(34) + x + chr(34) for x in was)})"))
    if c["cases"].get("left_out"):
        s += f": it leaves out {names_and(c['cases']['left_out'])}"
    if c["cases"].get("added"):
        s += f"{':' if not c['cases'].get('left_out') else ', and'} it adds {names_and(c['cases']['added'])}"
    s += "."
    if then_w or now_w:
        s += (f" Over the earlier cases it was {then_w}" if then_w else "") + ("; over" if then_w and now_w else " Over" if now_w else "") \
             + (f" these it is {now_w}" if now_w else "") + "."
    return s + " The value it must reach did not move; the cases did."


def plain_criterion(field: str) -> str:
    return str(field).replace("_", " ")


def subject_key(plan: dict, spec: dict) -> str:
    """What was held out, in a form that matches through spacing and case. It is the plan's `pair`, never
    the study's id: two studies of one subject must meet in the record whatever they are called."""
    key = spec.get("pair") or plan["data"]["held_out"]["pair"]

    def norm(v):
        if isinstance(v, dict):
            return {str(k).strip().casefold(): norm(x) for k, x in v.items()}
        return " ".join(str(v).split()).casefold()
    return json.dumps(norm(key), sort_keys=True)


def window_for(plan: dict, spec: dict) -> dict:
    return window_of(spec.get("window") or plan["data"]["held_out"]["window"])


def windows_overlap(a, b) -> bool:
    """Two windows overlap unless both are dated and apart. A window that cannot be read overlaps everything."""
    a, b = window_of(a), window_of(b)
    if a is None or b is None:
        return True
    return a["start"] <= b["end"] and b["start"] <= a["end"]


def unblindings_path(study: Study) -> Path:
    return study.d.parent / "unblindings.jsonl"  # one record of what has been unblinded, beside the studies, in the same commits


def record_lines(study: Study) -> list:
    """The record of what has been unblinded, one mapping per line; a line that does not parse is kept as unreadable."""
    return common.json_lines(unblindings_path(study))


def own_line(ev: list, line: dict) -> bool:
    """A line of the record is this study's own only when the fingerprint it carries is that of an
    `unblinding.started` event in this study's log. The directory's name proves nothing."""
    seq, _, h = str(line.get("started", "")).partition(":")
    return (seq.isdigit() and int(seq) < len(ev) and ev[int(seq)]["hash"] == h
            and ev[int(seq)]["kind"] == "unblinding.started")


def is_system_trial(plan: dict | None) -> bool:
    return isinstance(plan, dict) and plan.get("study_kind") == "system_trial"


def earlier_unblindings(study: Study, plan: dict, spec: dict, ev: list) -> list:
    """Unblindings other studies have already made of this pair and window.
    A window is unblinded once; whatever a later study finds there is
    exploratory, which is what makes inconclusive a final answer. A
    system trial's data is made at its own unblinding, so nothing earlier
    can have opened it."""
    if is_system_trial(plan):
        return []
    key, window = subject_key(plan, spec), window_for(plan, spec)
    lines = record_lines(study)
    cuts = {ln.get("started"): (ln.get("held_out") or {}).get("cut_off") for ln in lines if ln.get("kind") == "held-out"}

    def explored_window(e: dict):
        """An exploratory study that hold a release out explored the data as it stood, up to its cut-off, and nothing after it (A4-14)."""
        if e.get("kind") == "explored" and not e.get("window") and cuts.get(e.get("started")):
            return {"start": "0001-01-01", "end": cuts[e["started"]]}
        return e.get("window")
    # A forecast's plan, code and forecast were bound before any day of its window (factory version 0.62.0): another study's unblinding
    # that started after this study's registration bound a forecast (or in its second) cannot have shaped it, so it is not counted.
    reg = next((e for e in reversed(ev) if e["kind"] == "registration.recorded"), None)
    issued_at = reg["at"] if reg and isinstance(reg["data"].get("forecast"), dict) else None
    return [{k: e.get(k) for k in ("study", "dir", "test", "window", "at")} for e in lines
            if not own_line(ev, e) and e.get("key") == key and windows_overlap(explored_window(e), window)
            and not (issued_at and not e.get("kind") and str(e.get("at") or "") >= issued_at)]


def record_problems(study: Study, ev: list) -> list:
    """Where the record of what has been unblinded and this study's log disagree."""
    lines, p = record_lines(study), []
    for e in ev:
        if e["kind"] == "unblinding.started":
            mark = f"{e['seq']}:{e['hash']}"
            if not any(ln.get("started") == mark for ln in lines):
                p.append(f"the record of what has been unblinded ({unblindings_path(study).name}, beside the study) has no line for "
                         f"this study's {e['data']['test']} unblinding (event {e['seq']})")
    tests = sorted({str(ln.get("test")) for ln in lines if ln.get("dir") == study.d.name and not own_line(ev, ln)})
    for t in tests:
        p.append(f"the record of what has been unblinded holds a {t} unblinding made from this directory that this study log "
                 "does not contain (the log was cut back, or the directory is being used a second time)")
    return p


def unblindings_of(ev: list, test: str) -> tuple:
    started = [e for e in ev if e["kind"] == "unblinding.started" and e["data"]["test"] == test]
    retried = {e["data"]["n"] for e in ev if e["kind"] == "retry.recorded" and e["data"]["test"] == test}
    return started, retried


def involved(ev: list) -> set:
    """Everyone who ran, wrote or decided part of the study, by name without regard to case."""
    return {e["actor"].casefold() for e in ev if e["kind"] not in NOT_PART_OF_THE_WORK}


def ran_tests(ev: list) -> set:
    return {e["actor"].casefold() for e in ev if e["kind"] in ("test.run", "dry-run.run")}


# ---- the headline: the estimate and its interval in the plan's units, first in every request and finding (factory version 0.46.0) ----
HEADLINE_KEYS = ("estimate", "interval", "units")
HEADLINE_OPTIONAL = ("of", "decimals")  # factory version 0.49.1: what the estimate is of, in one line; the method's reported precision


def headline_of(plan) -> dict | None:
    """{estimate, low, high, level, units, name} from the plan's `headline`: the output record fields of the estimate and of its interval, the
    interval's level and the plan's units. A plan of kind `estimate` may give only `units`: its primary estimate gives the rest. None
    when the plan has no headline (a plan registered before factory version 0.46.0, or a system trial)."""
    h = plan.get("headline") if isinstance(plan, dict) else None
    if not isinstance(h, dict) or is_system_trial(plan):  # a system trial tests the machinery on a blind case: it has no headline
        return None
    if is_estimate(plan) and "estimate" not in h:
        e = next((x for x in items_of(plan) if x.get("role") == "primary"), None)
        h = {**h, "estimate": (e or {}).get("estimate"), "interval": (e or {}).get("interval")}
    iv = h.get("interval") or {}
    return {"estimate": h.get("estimate"), "low": iv.get("low"), "high": iv.get("high"), "level": iv.get("level"),
            "units": " ".join(str(h.get("units") or "").split()), "of": " ".join(str(h.get("of") or "").split()) or None,
            "decimals": h.get("decimals")}


def headline_problems(plan: dict, study: "Study | None") -> list:
    """The plan's `headline`, required from factory version 0.46.0 on for a plan not yet registered (a system trial apart): which output record field
    is the estimate, which two are its interval and at what level, and the plan's units, in words."""
    if is_system_trial(plan):
        return []
    registered = study is not None and any(e["kind"] == "registration.recorded" for e in study.events())
    if "headline" not in plan:
        return [] if registered or is_system_trial(plan) else [
            "missing `headline`: the estimate and its interval in the plan's units, which comes first in every request and the finding: "
            "{estimate: the output record field of the estimate, interval: {low: ..., high: ..., level: 0.95}, units: the plan's units in "
            "words, such as mm per year}" + ("; a plan of kind `estimate` may give only `units`, and its primary estimate gives the rest"
                                            if is_estimate(plan) else "")]
    h = plan["headline"]
    core = set(h) - set(HEADLINE_OPTIONAL) if isinstance(h, dict) else set()
    if not isinstance(h, dict) or core - set(HEADLINE_KEYS) or ("units" not in h) or (not is_estimate(plan) and core != set(HEADLINE_KEYS)):
        return ["`headline`: a mapping of exactly `estimate` (an output record field), `interval` ({low, high, level}) and `units` (words), "
                "and optionally `of` (what the estimate is of, in one line) and `decimals` (the method's reported precision)"
                + ("; a plan of kind `estimate` may give only `units`" if is_estimate(plan) else "")]
    got = headline_of(plan)
    p = []
    if not all(is_text(got[k]) for k in ("estimate", "low", "high")):
        p.append("`headline`: `estimate` and the interval's `low` and `high` are output record fields, dotted paths such as rate.estimate")
    if not is_num(got["level"]) or not 0 < float(got["level"]) < 1:
        p.append("`headline.interval.level`: the interval's level, a number between 0 and 1 such as 0.95")
    if len(got["units"].split()) < 1 or got["units"].replace(".", "").isdigit():
        p.append("`headline.units`: the plan's units, in words (such as mm per year)")
    if "of" in h and not (got["of"] and 3 <= len(got["of"].split()) <= 20 and "\n" not in str(h["of"]).strip()):
        p.append("`headline.of`: what the estimate is of, in one line of 3 to 20 words (such as: the excess of the later warming rate "
                 "over the earlier one)")
    if "decimals" in h and not (isinstance(h["decimals"], int) and not isinstance(h["decimals"], bool) and 0 <= h["decimals"] <= 6):
        p.append("`headline.decimals`: the decimals the method reports, a whole number from 0 to 6; leave it out and the tool gives two "
                 "significant figures of the interval's width")
    return p


def headline_values(plan, output_record) -> dict | None:
    """{value, low, high, level, units} read from an output record by the plan's headline, or None when the plan has none or the output record
    does not carry all three as numbers."""
    h = headline_of(plan)
    if not h or not isinstance(output_record, dict):
        return None
    try:
        v, lo, hi = (dig(output_record, h[k]) for k in ("estimate", "low", "high"))
    except (KeyError, TypeError):
        return None
    if not all(is_num(n) for n in (v, lo, hi)):
        return None
    shown = [repr(float(n)) if isinstance(n, float) else str(n) for n in (v, lo, hi)]
    reported = max(len(t.partition(".")[2]) if "e" not in t.lower() else 99 for t in shown)
    return {"value": float(v), "low": float(lo), "high": float(hi), "level": float(h["level"]), "units": h["units"], "of": h.get("of"),
            "decimals": h.get("decimals"), "reported": reported}


def estimate_of(plan: dict) -> str | None:
    """What the estimate is of, in one line (factory version 0.49.1): the headline's `of`; else the first clause of the primary estimate's
    or rule's `statement`, or of `quantity_estimated` before its colon, when that clause is 3 to 20 words; else None."""
    h = headline_of(plan) or {}
    if h.get("of"):
        return h["of"].rstrip(".")
    primary = next((x for x in items_of(plan) if x.get("role") == "primary"), None) if isinstance(plan, dict) else None
    for text, cut in (((primary or {}).get("statement"), r"[,;:(]"), (plan.get("quantity_estimated") if isinstance(plan, dict) else None, r"[:;,(]")):
        clause = re.split(cut, " ".join(str(text or "").split()), maxsplit=1)[0].strip().rstrip(".")
        if 3 <= len(clause.split()) <= 20:
            return clause
    return None


def headline_decimals(hv: dict) -> int:
    """The decimals every page gives the estimate and its interval at (factory version 0.49.1): the method's precision where the plan's
    headline states it (`decimals`); else two significant figures of the interval's width, and never more decimals than the output
    record itself gives. So 0.2552 with an interval of -0.1329 to 0.6433 reads 0.26 (-0.13 to 0.64): never four decimals by default."""
    d = hv.get("decimals")
    if isinstance(d, int) and not isinstance(d, bool) and 0 <= d <= 6:
        return d
    width = abs(float(hv["high"]) - float(hv["low"]))
    base = width if width > 0 else abs(float(hv["value"]))
    by_width = min(6, max(0, 1 - math.floor(math.log10(base)))) if base > 0 else 2
    reported = hv.get("reported")
    return min(by_width, reported) if isinstance(reported, int) else by_width


# One rule wherever a recorded number is printed (factory version 0.57.0, after the referee's report on the walkthrough's paper): round
# half up on the number's decimal string as recorded, away from zero for a negative one. A float's own formatting rounds on its binary
# value, so 0.475 read 0.47 and 0.065 read 0.07, in opposite directions. The rule is kept as source text because the tool's drawing of a
# figure runs as a script of its own and carries the same text (tools/parts/sf/writer.py, RENDERER).
HALF_UP_SOURCE = '''import decimal


def half_up(x, d):
    """x at d decimals, rounded half up on its decimal string as recorded (0.475 is 0.48, 0.065 is 0.07, -0.125 is -0.13), with no
    minus sign on a zero."""
    if float(x) in (float("inf"), float("-inf")):  # an unbounded value is given as the word, as a value that is no number is
        return "inf" if float(x) > 0 else "-inf"
    q = decimal.Decimal(repr(float(x))).quantize(decimal.Decimal(1).scaleb(-int(d)), rounding=decimal.ROUND_HALF_UP)
    t = format(q, "f")
    return t[1:] if t.startswith("-") and float(t) == 0 else t
'''
exec(HALF_UP_SOURCE)  # defines half_up here, from the text the figure's drawing carries


def rounded(x: float, d: int) -> str:
    """x at d decimals, by the one rule (`half_up`), with no minus sign on a zero."""
    return half_up(x, d)  # noqa: F821 (defined by the exec above)


def headline_words(hv: dict) -> str:
    """`0.26 C per decade (95 percent interval -0.13 to 0.64)`, at the decimals headline_decimals gives."""
    d = headline_decimals(hv)
    return (f"{rounded(hv['value'], d)} {hv['units']} ({hv['level'] * 100:g} percent interval {rounded(hv['low'], d)} to "
            f"{rounded(hv['high'], d)})")


SIGNED_NUMBER = re.compile(r"[-−]?\d+(?:\.\d+)?")


def leads_with_estimate(sentence: str, hv: dict) -> list:
    """Why a sentence does not lead with the estimate and its interval in the plan's units, then the verdict: empty when it does.
    A number counts as the estimate (or an end of the interval) when it is the value rounded to the decimals the sentence gives."""
    s = " ".join(str(sentence or "").split()).replace("−", "-")
    nums = [(m.start(), m.group(0)) for m in SIGNED_NUMBER.finditer(s)]

    def at(value: float):
        for pos, t in nums:
            dec = len(t.partition(".")[2])
            if abs(float(t) - value) <= 0.5 * 10 ** -dec + 1e-12 and (dec or float(t) == round(value)):
                return pos
        return None
    p, spots = [], {k: at(hv[k]) for k in ("value", "low", "high")}
    for k, words in (("value", "the estimate"), ("low", "the low end of the interval"), ("high", "the high end of the interval")):
        if spots[k] is None:
            p.append(f"{words} ({rounded(hv[k], headline_decimals(hv))})")
    if hv["units"].lower() not in s.lower():
        p.append(f"the plan's units ({hv['units']})")
    verdict = VERDICT_WORDS.search(s)
    if not p and verdict and verdict.start() < min(spots.values()):
        p.append(f"the estimate before the verdict (`{verdict.group(0)}` comes first)")
    return p


def first_sentence(text: str, skip=()) -> str:
    """The first sentence of a finding's own words: the first line that is no heading, with any of the sentences `skip` (a required
    standing sentence) taken off its front, cut at the first full stop that ends a sentence."""
    for ln in str(text or "").splitlines():
        t = " ".join(ln.split())
        if not t or t.startswith("#"):
            continue
        for words in skip:
            if t.startswith(words):
                t = t[len(words):].strip()
        if not t:
            continue
        return re.split(r"(?<=[.!?])\s+(?=[A-Z(*])", t)[0]
    return ""


def model_knows_problems(plan: dict, study: "Study | None") -> list:
    """`model_may_already_know`, required from factory version 0.46.0 on for a plan not yet registered (a system trial apart): one plain
    sentence, written by the agent, on what the model may know about the data and the question from its training. The registration request
    shows it first."""
    if is_system_trial(plan):
        return []
    registered = study is not None and any(e["kind"] == "registration.recorded" for e in study.events())
    if "model_may_already_know" not in plan:
        return [] if registered else ["missing `model_may_already_know`: one plain sentence on what the model may already know about this data "
                                  "and this question from its training (for example: that the years held out are public and the model "
                                  "may know how warm they were)"]
    return [] if one_plain_sentence(plan["model_may_already_know"]) else [
        "`model_may_already_know` is one plain sentence, five words or more, with one full stop at its end"]
