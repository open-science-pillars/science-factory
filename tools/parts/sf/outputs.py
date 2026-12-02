# Part of tools/sf.py: the final outputs of a study (definition 0.49.0): the result page (RESULT.md, one phone screen), the notebook
# built on demand after the unblinding, and the paper draft. Not a tool and not a module of its own: sf.py runs this file from its
# source text in its own globals at the place it stood (`_part("outputs")`), so every name here is the tool's and the tool's are its.

RESULT_FILE = "RESULT.md"
RESULT_KEYS = ("means", "caveats", "sections")  # the plain-words slots the agent writes; everything else on the page is the tool's
STANDS, ESTIMATE_LINE, CAVEATS_HEAD = "**How it stands.**", "**The estimate.**", "**What could change the conclusion.**"
FOOTER = "*Every number on this page is filled from the output record"
PAGE_NUMBER = re.compile(r"(?<![A-Za-z0-9_./-])[-\u2212]?\d+(?:[.,]\d+)?(?![A-Za-z0-9_])")
NOT_INTO_A_COPY = ("study-log.jsonl", "notes", "verdicts", "__pycache__", "lock-request", "signature-request", "void-request")


def output_settings_of(factory=None) -> dict:
    """The scientist's settings of the final outputs (common.output_settings), from the definition's factory.yaml."""
    try:
        return common.output_settings(definition_of(Path(factory or FACTORY)))
    except ValueError as e:
        raise Refused(f"{e}. `uv run tools/check_factory.py` says the same; the defaults are words 250, figures 1, caveats 3")


def page_needed(plan: dict) -> bool:
    """Whether a study has a result page: a plan with a headline (the estimate and its interval in its units). A system trial has
    none (it checks the factory, and is never signed as a finding), nor has a plan registered before definition 0.46.0."""
    return headline_of(plan) is not None


def beside_the_studies(study: Study, what: str) -> Path:
    """Where an output that is not part of the study's record goes: `<what>/<STUDY>/` beside the folder that holds the studies
    (the repository's top when the studies are in `studies/`), never inside the study."""
    top = study.d.parent.parent if study.d.parent.name == "studies" else study.d.parent
    return top / what / study.d.name


def numbers_of(obj) -> list:
    """Every number in a JSON value, read all the way down (a flag is no number)."""
    if isinstance(obj, bool):
        return []
    if isinstance(obj, (int, float)):
        return [float(obj)] if math.isfinite(float(obj)) else []
    if isinstance(obj, dict):
        return [n for v in obj.values() for n in numbers_of(v)]
    if isinstance(obj, list):
        return [n for v in obj for n in numbers_of(v)]
    return []


def output_record_numbers(study: Study, ev: list, plan: dict) -> set:
    """The numbers the study's output records hold: every receipt in receipts/ whose checksum the log records for a run (a test, a dry
    run, an unblinding), and each interval's level as a percentage (95 for 0.95), as the tool writes it."""
    logged = {e["data"].get("receipt_sha") for e in ev if e["kind"] in ("test.run", "rehearsal.run", "opening.finished")}
    out = set()
    for f in sorted((study.d / "receipts").glob("*.json")) if (study.d / "receipts").is_dir() else []:
        if sha_file(f) in logged:
            with contextlib.suppress(OSError, ValueError):
                out |= set(numbers_of(json.loads(f.read_text())))
    h = headline_of(plan) or {}
    levels = [h.get("level")] + [(x.get("interval") or {}).get("level") for x in items_of(plan)]
    out |= {float(v) * 100 for v in levels if is_num(v)}
    return out


def backed_by(token: str, numbers: set) -> bool:
    """A number as a page gives it is in an output record: a whole number exactly, a decimal as a recorded value rounded to the
    decimals it shows."""
    t = token.replace("\u2212", "-").replace(",", ".")
    dec = len(t.partition(".")[2])
    v = float(t)
    if not dec:
        return any(v == n for n in numbers)
    return any(abs(v - n) <= 0.5 * 10 ** -dec + 1e-12 for n in numbers)


YEAR = re.compile(r"[12]\d{3}")  # a four-digit whole number from 1000 to 2999, unsigned, read as a year
AFTER_VERSION = re.compile(r"\b(?:versions?|releases?|v)\s+(?:\d+(?:\.\d+)*\s*(?:,|and|or|to)\s*)*$", re.I)


def not_a_result(body: str, m) -> bool:
    """A number in the words that does not look like a result (definition 0.49.1): a year (1000 to 2999, whole and unsigned, with no
    percent sign after it), or a version number (after "version", "versions" or "release", alone or in a list such as 3 and 4)."""
    t = m.group(0)
    if YEAR.fullmatch(t) and not body[m.end():m.end() + 2].lstrip().startswith("%"):
        return True
    return bool(AFTER_VERSION.search(body[max(0, m.start() - 60):m.start()]))


def loose_numbers(text: str, numbers: set) -> list:
    """The numbers of a page that look like results and that no output record holds, in the order they stand: the footer, the tool's
    estimate line (its numbers are the output record's, checked apart) and the links to figures apart; years and version numbers
    are words, not results."""
    body = "\n".join(ln for ln in text.splitlines() if not ln.startswith((FOOTER, ESTIMATE_LINE)))
    body = re.sub(r"\]\([^)]*\)", "]", body)
    return [m.group(0) for m in PAGE_NUMBER.finditer(body) if not backed_by(m.group(0), numbers) and not not_a_result(body, m)]


def page_words(text: str) -> int:
    """The words of a page as its budget counts them: every line, the tool's included; a link's target is not read."""
    return common.counted_words(re.sub(r"\]\([^)]*\)", "]", str(text or "")))


def words_file_problems(given, settings: dict) -> list:
    """Why the agent's words for the page are not the slots the page has, in words."""
    page = settings["result_page"]
    if not isinstance(given, dict):
        return ["the words file is a mapping: means (what the result means, in plain words), caveats (a list, each a caveat that would "
                "change the conclusion)" + (", sections (one entry for each section the settings add)" if page["sections"] else "")]
    p = [f"`{k}` is not a slot of the page (its slots: {', '.join(RESULT_KEYS)}); the numbers, the figures and the standing are the tool's"
         for k in given if k not in RESULT_KEYS]
    if len(str(given.get("means") or "").split()) < 5:
        p.append("`means` says in plain words, five or more, what the result means for the question")
    cav = given.get("caveats")
    if not isinstance(cav, list) or not cav or not all(isinstance(c, str) and len(c.split()) >= 3 for c in cav):
        p.append("`caveats` is a list of one or more caveats, each a sentence on what would change the conclusion: the one that changes "
                 "it is never left off")
    elif len(cav) > page["caveats"]:
        p.append(f"`caveats` holds {len(cav)}, and the settings show at most {page['caveats']}: keep those that would change the conclusion")
    sec = given.get("sections") or {}
    if not isinstance(sec, dict) or set(map(str, sec)) != set(page["sections"]) or not all(str(v or "").strip() for v in sec.values()):
        if page["sections"] or sec:
            p.append("`sections` gives words for exactly the sections the settings add (" + (", ".join(page["sections"]) or "none") + ")")
    return p


def page_standing(study: Study, ev: list, factory=None) -> str:
    """How the study stands, in the scientist's words: the sign-off once it is made, else the registration of the plan."""
    one = one_scientist(study, factory)
    sig = study.last("signature.recorded")
    if sig:
        s = standing_of(ev, sig, ask_now(study, ev, sig, "signature", factory))
        said = "Signed off" if sig["data"].get("decision") == "signed" else "The scientist who signs off declined to sign it off"
        return f"{said}. {common.plain_standing('The sign-off', s, one)}."
    lock = study.last("lock.recorded")
    s = standing_of(ev, lock, ask_now(study, ev, lock, "lock", factory)) if lock else None
    return f"Not signed off yet. {common.plain_standing('The registration of the plan', s, one)}."


def estimate_sentence(study: Study, plan: dict, ev: list) -> str:
    """The number with its interval, from the output record, then the verdict (none for an estimate registered in advance)."""
    finished = [e for e in ev if e["kind"] == "opening.finished"]
    hv = opening_headline(study, plan, finished)
    if not hv:
        raise Refused("the output record of the unblinding does not carry the plan's headline (the estimate and its interval), so the page "
                      "has no number to show; the finding says what the method gave")
    of = estimate_of(plan)
    said = f"{of[0].upper() + of[1:]}: {headline_words(hv)}" if of else headline_words(hv)
    if is_estimate(plan):
        return f"{ESTIMATE_LINE} {said}; an estimate registered in advance, with no verdict."
    outcomes = finished[-1]["data"].get("outcomes") or {}
    primary = next((r["id"] for r in items_of(plan) if r.get("role") == "primary"), None)
    return f"{ESTIMATE_LINE} {said}; under the registered rule {primary}: {common.outcome_words(outcomes.get(primary, 'no result'))}."


NO_FIGURE = "*No figure: the unblinding drew none, and the finding shows none.*"


def page_figures(study: Study, ev: list) -> list:
    """The figures the page may show (definition 0.49.1): those the unblinding drew; else those the attached finding shows (an image it
    links that is a file in the study); else none, and the page says so."""
    figs = opening_figures(study, ev)
    if figs:
        return figs
    att = attached_finding(ev)
    if not att:
        return []
    f = study.d / att["data"]["file"]
    try:
        text = f.read_text(errors="replace")
    except OSError:
        return []
    out = []
    for alt, target in re.findall(r"!\[([^\]]*)\]\(([^)\s]+)\)", text):
        q = (f.parent / target).resolve()
        if q.is_file() and q.is_relative_to(study.d.resolve()) and alt.strip():
            out.append({"file": q.relative_to(study.d.resolve()).as_posix(), "caption": alt.strip()})
    return out


def render_result(study: Study, plan: dict, ev: list, words: dict, settings: dict, factory=None) -> str:
    """RESULT.md: the tool's lines (the number with its interval, the standing, the figures, the footer) around the agent's words."""
    page = settings["result_page"]
    att = attached_finding(ev)
    finished = [e for e in ev if e["kind"] == "opening.finished"]
    lines = [f"# The result of {plan['study']}", "", estimate_sentence(study, plan, ev), "", f"{STANDS} {page_standing(study, ev, factory)}", "",
             " ".join(str(words["means"]).split()), ""]
    figs = page_figures(study, ev)[:page["figures"]]
    for f in figs:
        lines += [f"![{f['caption']}]({f['file']})", "", f"*{' '.join(str(f['caption']).split())}*", ""]
    if not figs and page["figures"]:
        lines += [NO_FIGURE, ""]
    lines += [CAVEATS_HEAD, ""] + [f"- {' '.join(str(c).split())}" for c in words["caveats"]] + [""]
    for head in page["sections"]:
        lines += [f"## {head}", "", " ".join(str(words["sections"][head]).split()), ""]
    lines += [f"{FOOTER} (`{finished[-1]['data'].get('receipt')}`); the words are the analysis agent's, checked by the review of the "
              f"finding. The finding in full: `{att['data']['file'] if att else 'none attached'}`.*", ""]
    return "\n".join(lines)


def result_page_problems(study: Study, plan: dict, ev: list, text: str, settings: dict) -> list:
    """Why a result page is not one the settings allow, in words: over its words or figures, without the number with its interval, the
    standing or the caveat that changes the conclusion, without a section the settings add, or with a number no output record holds."""
    page, p = settings["result_page"], []
    n = page_words(text)
    if n > page["words"]:
        p.append(f"it takes {n} words, and the settings allow {page['words']}: say the meaning and the caveats in fewer")
    est = next((ln for ln in text.splitlines() if ln.startswith(ESTIMATE_LINE)), "")
    hv = opening_headline(study, plan, [e for e in ev if e["kind"] == "opening.finished"])
    if not est or (hv and leads_with_estimate(est[len(ESTIMATE_LINE):], hv)):
        p.append("it does not carry the number with its interval, from the output record")
    if not any(ln.startswith(STANDS) and len(ln.split()) > 3 for ln in text.splitlines()):
        p.append("it does not say how the study stands")
    lines = text.splitlines()
    at = lines.index(CAVEATS_HEAD) if CAVEATS_HEAD in lines else None
    caveats = []
    if at is not None:
        for ln in lines[at + 1:]:
            if ln.startswith("- "):
                caveats.append(ln)
            elif ln.strip():
                break
    if not caveats:
        p.append("it does not carry the caveat that changes the conclusion")
    elif len(caveats) > page["caveats"]:
        p.append(f"it shows {len(caveats)} caveats, and the settings allow {page['caveats']}")
    figs = sum(1 for ln in lines if ln.startswith("!["))
    if figs > page["figures"]:
        p.append(f"it shows {figs} figures, and the settings allow {page['figures']}")
    for head in page["sections"]:
        if f"## {head}" not in lines:
            p.append(f"it lacks the section the settings add, `{head}`")
    loose = loose_numbers(text, output_record_numbers(study, ev, plan))
    if loose:
        p.append("it gives numbers that no output record of this study holds: " + ", ".join(dict.fromkeys(loose)) + " (every number on the "
                 "page is one a run recorded; say the others in words, or leave them to the finding)")
    return p


def result_written(ev: list):
    """The last result page written for the finding in force, or None."""
    att = attached_finding(ev)
    got = [e for e in ev if e["kind"] == "result.written" and att and e["seq"] > att["seq"]]
    return got[-1] if got else None


def result_in_force_problem(study: Study, plan: dict, ev: list, factory=None) -> str | None:
    """Why the result page on disk is not the page written for the finding in force and still allowed by the settings; None when it is."""
    w = result_written(ev)
    if not w:
        return ("no result page is written for the finding in force: the analysis agent writes it at the finding step "
                f"(`sf.py result --file <words.yaml>`), after the finding is attached")
    if sha_file(study.d / RESULT_FILE) != w["data"]["sha"]:
        return f"{RESULT_FILE} is not the page that was written (its checksum differs): write it again with `sf.py result`"
    problems = result_page_problems(study, plan, ev, (study.d / RESULT_FILE).read_text(errors="replace"), output_settings_of(factory))
    return ("the result page is not one the settings allow: " + "; ".join(problems)) if problems else None


def result_page_status(study: Study) -> dict:
    """For `status`, once a finding is in force on a plan with a headline: whether its result page is written, and what comes next."""
    ev = study.events()
    try:
        plan = study.plan()
    except (OSError, ValueError, Refused, yaml.YAMLError):
        return {}
    if not attached_finding(ev) or not page_needed(plan):
        return {}
    if result_written(ev):
        return {"result_page": f"written: {RESULT_FILE}, which the review reads with the finding and the request to sign off shows first"}
    return {"result_page": "not written yet: the analysis agent writes it now (`sf.py result`, the skill write-the-result-page), before the review"}


def cmd_result(study: Study, a) -> None:
    """Write RESULT.md at the finding step: one phone screen, every number and figure filled from the output record, the agent's words
    in the slots, refused over the settings' lengths or without the number, the standing or the caveat that changes the conclusion."""
    factory = getattr(a, "factory", None)
    study.check_actor(a.by)
    ev = study.events()
    plan = study.plan()
    if not page_needed(plan):
        raise Refused("this study's plan has no headline (a system trial, or a plan registered before definition 0.46.0), so it has no "
                      "result page: its finding is its result")
    if not attached_finding(ev):
        raise Refused("the result page is written at the finding step, after the finding is attached (`sf.py attach`); there is none in force")
    if study.last("signature.recorded"):
        raise Refused("the sign-off is made; the page was refreshed with its standing then, and nothing is written after it")
    settings = output_settings_of(factory)
    src = Path(a.file).resolve()
    try:
        given = yaml.safe_load(src.read_text())
    except (OSError, yaml.YAMLError) as e:
        raise Refused(f"the words file {a.file} cannot be read as YAML ({' '.join(str(e).split())[:120]})")
    problems = words_file_problems(given, settings)
    if problems:
        raise Refused("the words for the result page are not complete: " + "; ".join(problems) + ". Nothing was written")
    study.check_writer(a.by)
    text = render_result(study, plan, ev, given, settings, factory)
    problems = result_page_problems(study, plan, ev, text, settings)
    if problems:
        raise Refused("the result page would not be one screen as the settings say: " + "; ".join(problems) + ". Nothing was written")
    (study.d / RESULT_FILE).write_text(text)
    study.append(a.by, "result.written", {"file": RESULT_FILE, "sha": sha_file(study.d / RESULT_FILE), "words_sha": sha_file(src),
                                          "finding_sha": attached_finding(ev)["data"]["sha"], "words": page_words(text)})
    print(f"result page written: {RESULT_FILE} ({page_words(text)} of {settings['result_page']['words']} words). Next: the review agent "
          "reads it with the finding; the request to sign off shows it first.")


def result_for_the_request(study: Study) -> list:
    """The result page as the request to sign off shows it, first: under a heading of its own, its links read from the request's folder."""
    text = (study.d / RESULT_FILE).read_text(errors="replace")
    lines = []
    for ln in text.splitlines():
        if ln.startswith("# "):
            continue
        ln = re.sub(r"\]\((?![a-z]+:|/|#)", "](../", ln)
        lines.append("###" + ln[2:] if ln.startswith("## ") else ln)
    return ["## The result, on one screen", "", *lines, ""]


def refresh_result(study: Study, factory=None) -> None:
    """At the sign-off: the page's standing line says how the sign-off stands. Nothing else on the page changes."""
    f = study.d / RESULT_FILE
    if not f.is_file() or not study.last("result.written"):
        return
    ev = study.events()
    line = f"{STANDS} {page_standing(study, ev, factory)}"
    text = f.read_text(errors="replace")
    f.write_text("\n".join(line if ln.startswith(STANDS) else ln for ln in text.splitlines()) + "\n")
    print(f"result page refreshed with the standing of the sign-off: {RESULT_FILE}")


def after_the_sign_off(study: Study, factory=None) -> None:
    """What follows a recorded sign-off: the result page refreshed, and the paper draft when the scientist's setting turns it on.
    Neither can undo the sign-off, so a fault in either is said and nothing more."""
    try:
        refresh_result(study, factory)
        sig = study.last("signature.recorded")
        if sig and sig["data"].get("decision") == "signed" and output_settings_of(factory)["paper_draft"]["after_sign_off"]:
            where = write_paper_draft(study, factory)
            print(f"paper draft written, as your setting asks (outputs.paper_draft.after_sign_off): {where}")
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"after the sign-off (a warning; the sign-off stands): {e}")


# ---- the notebook, built on demand after the unblinding -------------------------------------------------------------------------
NOTEBOOK_MARIMO = "marimo==0.26.0"
REGISTERED_FILE = "registered.py"  # the notebook's helper beside it: the rerun, out of the scientist's way (definition 0.49.1)


def registered_command(study: Study, plan: dict, ev: list) -> tuple:
    """(the command of the last unblinding as the notebook runs it, with @STUDY@ and @PYTHON@ for the copy and the interpreter; that
    unblinding's event)."""
    fin = [e for e in ev if e["kind"] == "opening.finished" and e["data"].get("exit") == 0]
    if not fin:
        raise Refused("the notebook exists only after the hold-out data is unblinded and the registered analysis has run on it; it has not")
    spec = plan["tests"][fin[-1]["data"]["test"]]
    seed = study_seed(ev)
    argv = []
    for i, w in enumerate(spec["command"]):
        if i == 0 and str(w) == "{python}":
            argv.append("@PYTHON@")
            continue
        argv.append(study.expand(w, plan, study_dir=Path("@STUDY@"), seed=seed))
    return argv, fin[-1]


NOTEBOOK = '''# /// script
# requires-python = ">=3.11"
# dependencies = @DEPENDENCIES@
# ///
\"\"\"The notebook of @ID@, built by `sf.py notebook` after the unblinding. Its first cell reruns the registered analysis on the output
record's inputs and stops if the number differs; the section headed "not registered" follows, for variations. It reads the study and
never writes into it. Open it with `uv run marimo edit @NAME@`; for Jupyter, `uv run marimo export ipynb @NAME@ -o @STEM@.ipynb`.
The rerun itself is in registered.py beside it (definition 0.49.1), which logs every run in runs.jsonl and makes its copy of the
study afresh in rerun/ on each run, so one copy is kept. The header lists the method's own packages, so a variation can use its code.\"\"\"
import marimo

__generated_with = "0.26.0"
app = marimo.App()


@app.cell(hide_code=True)
def _():
    import sys
    import marimo as mo
    sys.dont_write_bytecode = True  # no bytecode left beside the notebook
    import registered  # beside this notebook: the registered analysis, rerun in a copy of the study, each run logged

    run = registered.rerun(in_notebook=mo.running_in_notebook())
    copy = run["copy"]
    mo.stop(not run["same"], mo.md(f"**Stopped.** {run['said']} Nothing below runs."))
    mo.md(f"**{run['said']}**")
    return copy, mo, registered, run


@app.cell(hide_code=True)
def _(mo):
    mo.md(\"\"\"
    ## Not registered

    Everything below is exploring on data that is now used up. It is not the registered analysis, it changes nothing in the finding,
    and a number found here is a preliminary result at most: a new question for a new study with hold-out data of its own.
    \"\"\")
    return


@app.cell
def _(mo, registered, run):
    receipt = run["receipt"]  # the rerun's output record, to vary from here
    mo.md(registered.table(receipt))
    return (receipt,)


if __name__ == "__main__":
    app.run()
'''


REGISTERED_HELPER = '''\"\"\"The rerun of @ID@'s registered analysis, for the notebook beside this file (written by `sf.py notebook`, definition 0.49.1).
It copies the study into rerun/ beside this file (afresh on each run, in place of the last run's copy), checks that the inputs are
the output record's by checksum, runs the registered command there, and compares the number with the registered one. Every run is
logged in runs.jsonl beside it, with where its copy is. It reads the study and never writes into it.\"\"\"
import datetime
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

STUDY = Path(@STUDY_DIR@)  # read, never written
HERE = Path(__file__).resolve().parent
COMMAND = @COMMAND@
DATA, DATA_SHA = @DATA@, @DATA_SHA@
RECEIPT = @RECEIPT@
FIELDS = @FIELDS@
REGISTERED = @REGISTERED@
NOT_COPIED = @NOT_COPIED@
UNITS, LEVEL, DECIMALS = @UNITS@, @LEVEL@, @DECIMALS@  # the page's rounding: the same digits as the result page


def dig(obj, path):
    for part in path.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def words(v: dict) -> str:
    \"\"\"An estimate and its interval, at the result page's digits.\"\"\"
    def r(x):
        t = f"{x:.{DECIMALS}f}"
        return t[1:] if t.startswith("-") and float(t) == 0 else t
    return f"{r(v['estimate'])} {UNITS} ({LEVEL:g} percent interval {r(v['low'])} to {r(v['high'])})"


def rerun(in_notebook: bool = True) -> dict:
    \"\"\"Run the registered analysis again in a fresh copy: {same, said, got, copy, receipt}. Outside a notebook a difference stops.\"\"\"
    work = HERE / "rerun"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    copy = work / "study"
    shutil.copytree(STUDY, copy, ignore=lambda folder, names: [n for n in names if n in NOT_COPIED])
    seen = hashlib.sha256((copy / DATA).read_bytes()).hexdigest() if (copy / DATA).is_file() else None
    (copy / RECEIPT).unlink(missing_ok=True)
    argv = [w.replace("@STUDY@", str(copy)) for w in COMMAND]
    if argv[0] == "@PYTHON@":
        argv = ["uv", "run", "--no-config", "--script"] + argv[1:]
    env = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip())}
    done = subprocess.run(argv, cwd=copy, capture_output=True, text=True, env=env) if seen == DATA_SHA else None
    try:
        receipt = json.loads((copy / RECEIPT).read_text())
        got = {k: float(dig(receipt, f)) for k, f in FIELDS.items()}
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        receipt, got = None, None
    same = got is not None and all(round(got[k], 10) == round(REGISTERED[k], 10) for k in REGISTERED)
    said = ("The inputs are not the output record's (the data's checksum differs), so the registered analysis was not rerun." if seen != DATA_SHA else
            f"The rerun wrote no number (exit {done.returncode}): {done.stderr[-300:]}" if got is None else
            f"The registered analysis, rerun, gives {words(got)}, and the registered number is {words(REGISTERED)}." if not same else
            f"The registered analysis, rerun, gives {words(got)}, the registered number.")
    with (HERE / "runs.jsonl").open("a") as log:
        log.write(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "kind": "rerun",
                              "same": same, "got": got, "registered": REGISTERED, "copy": str(copy)}, sort_keys=True) + "\\n")
    if not in_notebook:
        print(said if same else f"STOPPED: {said}")
        if not same:
            raise SystemExit(f"STOPPED: {said}")
    return {"same": same, "said": said, "got": got, "copy": copy, "receipt": receipt}


def table(receipt) -> str:
    \"\"\"The output record as a small table of its named fields (Markdown): the plan's estimate and interval first, then each other
    number or short word it holds; long checksums are left out.\"\"\"
    flat = {}

    def walk(obj, at=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, f"{at}.{k}" if at else str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, f"{at}.{i}")
        elif isinstance(obj, (int, float, str)) and not isinstance(obj, bool) and not (isinstance(obj, str) and (len(obj) > 60 or len(obj) == 64)):
            flat[at] = obj
    walk(receipt or {})
    named = {f: k for k, f in FIELDS.items()}
    order = [f for f in FIELDS.values() if f in flat] + [f for f in flat if f not in named]
    rows = [f"| {f} | {named.get(f, '')} | {flat[f]} |" for f in order]
    return "\\n".join(["**The rerun's output record.**", "", "| field | in the plan | value |", "|:---|:---|---:|", *rows])
'''


def folder_to_write(out: Path, what: str) -> None:
    """Make the folder an output goes to, or refuse in words that say why (definition 0.49.1: inside the agent's sandbox a folder at
    the repository's top cannot be made, which was said as a malformed file)."""
    try:
        out.mkdir(parents=True, exist_ok=True)
        probe = out / ".can-write"
        probe.write_text("")
        probe.unlink()
    except OSError as e:
        raise Refused(f"the {what} cannot be written in {out} ({e.strerror or type(e).__name__}): this folder cannot be made or written "
                      f"here. Inside the agent's sandbox in local mode the launcher makes notebooks/ and paper-drafts/ before the session "
                      f"(harness.yaml, folders_made_at_start), so start the session again with it, or name a folder you can write with "
                      f"`--out`, outside the study. Nothing was written")


def notebook_dependencies(study: Study, plan: dict, fin: dict) -> list:
    """The notebook's packages: marimo and pyyaml, and every package a script of the registered command lists in its own PEP 723
    header (definition 0.49.1: a variation that uses the method's own code needs them)."""
    deps = [NOTEBOOK_MARIMO, "pyyaml"]
    for w in plan["tests"][fin["data"]["test"]]["command"]:
        word = study.expand(w, plan, study_dir=study.d, seed=study_seed(study.events()))
        f = Path(word)
        if word.endswith(".py") and f.is_file():
            with contextlib.suppress(OSError, ValueError):
                meta = fence.inline_metadata(f.read_text(errors="replace")) or {}
                deps += [str(d) for d in meta.get("dependencies") or [] if isinstance(d, str)]
    return list(dict.fromkeys(deps))


def cmd_notebook(study: Study, a) -> None:
    """Build a marimo notebook outside the study, after the unblinding: its first cell reruns the registered analysis on the output
    record's inputs and stops if the number differs; then a section headed "not registered". It writes nothing into the study."""
    study.check_actor(a.by)
    ev = study.events()
    plan = study.plan()
    if not page_needed(plan):
        raise Refused("this study's plan has no headline, so the notebook has no registered number to rerun and check")
    argv, fin = registered_command(study, plan, ev)
    h = headline_of(plan)
    hv = opening_headline(study, plan, [fin])
    if not hv:
        raise Refused("the output record of the unblinding does not carry the plan's headline, so there is no registered number to check")
    out = Path(a.out).resolve() if getattr(a, "out", None) else beside_the_studies(study, "notebooks")
    if out == study.d or out.is_relative_to(study.d):
        raise Refused("the notebook never goes into the study: name a folder outside it")
    study.check_writer(a.by)
    folder_to_write(out, "notebook")
    name = f"{study.d.name.lower()}-notebook.py"
    fill = {"@DEPENDENCIES@": json.dumps(notebook_dependencies(study, plan, fin)), "@ID@": plan["study"], "@NAME@": name, "@STEM@": name[:-3],
            "@STUDY_DIR@": repr(str(study.d)), "@COMMAND@": repr(argv), "@DATA@": repr(fin["data"]["data"]),
            "@DATA_SHA@": repr(fin["data"]["data_sha"]), "@RECEIPT@": repr(fin["data"]["receipt"]),
            "@FIELDS@": repr({"estimate": h["estimate"], "low": h["low"], "high": h["high"]}),
            "@REGISTERED@": repr({"estimate": hv["value"], "low": hv["low"], "high": hv["high"]}),
            "@NOT_COPIED@": repr(list(NOT_INTO_A_COPY)), "@UNITS@": repr(hv["units"]), "@LEVEL@": repr(hv["level"] * 100),
            "@DECIMALS@": repr(headline_decimals(hv))}
    for target, template in ((name, NOTEBOOK), (REGISTERED_FILE, REGISTERED_HELPER)):
        text = template
        for k, v in fill.items():
            text = text.replace(k, v)
        (out / target).write_text(text)
    with (out / "runs.jsonl").open("a") as log:
        log.write(json.dumps({"at": now(), "kind": "built", "by": a.by, "model": study.model, "study": study.d.name,
                              "log_head": f"{ev[-1]['seq']}:{ev[-1]['hash']}", "notebook_sha": sha_file(out / name),
                              "helper_sha": sha_file(out / REGISTERED_FILE)}, sort_keys=True) + "\n")
    print(f"notebook written: {out / name}, outside the study. Its first cell reruns the registered analysis and stops if the number "
          f"differs; below it, a section headed \"not registered\". Open it with `uv run marimo edit {out / name}`; for Jupyter, "
          f"`uv run marimo export ipynb {out / name} -o {out / name[:-3]}.ipynb`. Its runs are logged in {out / 'runs.jsonl'}.")


# ---- the paper draft: methods and results, as Markdown and LaTeX, citations only from what the work read -------------------------
RUNNING_HEAD = "DRAFT: not a finding, not for submission"  # short enough for the page's head (definition 0.49.1); the full stamp is in the text
TEX_SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
               "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def tex(s) -> str:
    return "".join(TEX_SPECIAL.get(c, c) for c in " ".join(str(s).split()))


CITE = re.compile(r"^(?P<authors>[^()]+?)\s*\((?P<year>1[5-9]\d\d|20\d\d)[a-z]?\)\s*[,.:]?\s*(?P<rest>.*)$")


def cite_fields(c: dict) -> dict:
    """The BibTeX fields of one citation from the plan's record of what is published (definition 0.49.1): from a `cite` written as
    `Authors (year), Title, where it appeared`, the author (joined by "and"), the year, the title and the rest as howpublished; a cite
    in another form is the title whole. The summary (`says`) goes in `annote`, never in the title."""
    cite = " ".join(str(c.get("cite") or "").split())
    m = CITE.match(cite)
    f = {}
    if m and m.group("rest"):
        names = [n for n in re.split(r"\s*(?:,|\band\b|&)\s*", re.sub(r"\s+et al\.?$", " and others", m.group("authors").strip())) if n]
        f["author"] = " and ".join(names)
        f["year"] = m.group("year")
        title, _, where = m.group("rest").partition(", ")
        f["title"] = title.strip().rstrip(".")
        if where.strip():
            f["howpublished"] = where.strip().rstrip(".")
    else:
        f["title"] = cite.rstrip(".")
        y = re.findall(r"\b(1[5-9]\d\d|20\d\d)\b", cite)
        if y:
            f["year"] = y[0]
    if str(c.get("says") or "").strip():
        f["annote"] = " ".join(str(c["says"]).split())
    return f


def bib_entry(key: str, c: dict) -> str:
    """One @misc entry: the title in double braces so BibTeX keeps its capitals, the link as a url note."""
    f = cite_fields(c)
    lines = [f"  author = {{{tex(f['author'])}}}"] if f.get("author") else []
    lines += [f"  title = {{{{{tex(f['title'])}}}}}"] + ([f"  year = {{{f['year']}}}"] if f.get("year") else [])
    lines += [f"  howpublished = {{{tex(f['howpublished'])}}}"] if f.get("howpublished") else []
    lines += [f"  note = {{\\url{{{str(c['link']).strip()}}}}}", f"  annote = {{{tex(f['annote'])}}}"] if f.get("annote") else [
        f"  note = {{\\url{{{str(c['link']).strip()}}}}}"]
    return f"@misc{{{key},\n" + ",\n".join(lines) + "\n}"


def cite_key(c: dict, n: int) -> str:
    words = re.findall(r"[A-Za-z]+", str(c.get("cite") or ""))
    year = re.findall(r"\b(1[89]\d\d|20\d\d)\b", str(c.get("cite") or ""))
    return f"{(words[0] if words else 'work').lower()}{year[0] if year else ''}{chr(96 + n) if n else ''}"


def tex_problems(text: str) -> list:
    """A simple test that a .tex file is well formed: braces balance (an escaped brace apart), each \\begin has its \\end in order, and
    the document begins and ends."""
    p, depth = [], 0
    body = re.sub(r"\\[{}%&$#_]", "", re.sub(r"(?m)(?<!\\)%.*$", "", text))
    for ch in body:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth < 0:
            p.append("a closing brace with no opening one")
            break
    if depth > 0:
        p.append(f"{depth} brace(s) not closed")
    stack = []
    for kind, env in re.findall(r"\\(begin|end)\{([^}]*)\}", body):
        if kind == "begin":
            stack.append(env)
        elif not stack or stack.pop() != env:
            p.append(f"\\end{{{env}}} does not close the environment opened before it")
            break
    if stack:
        p.append("environments not closed: " + ", ".join(stack))
    if "\\documentclass" not in body or "\\begin{document}" not in body:
        p.append("no \\documentclass or \\begin{document}")
    return p


def paper_parts(study: Study, plan: dict, ev: list, factory=None) -> dict:
    """The facts of the draft, every number from the output record: the stamp, the methods and the results, and the citations."""
    fin = [e for e in ev if e["kind"] == "opening.finished"]
    if not fin:
        raise Refused("the paper draft is written after the unblinding: there is no result to write yet")
    hv = opening_headline(study, plan, fin)
    stamp = f"DRAFT, written by the tool from the study's record on {now()[:10]}; not a finding and not for submission. {page_standing(study, ev, factory)}"
    lock = study.last("lock.recorded")
    held = (plan.get("data") or {}).get("held_out") or {}
    w = held.get("window") or {}
    methods = [f"The question, registered in advance: {' '.join(str(plan['question']).split())}",
               f"Quantity estimated: {' '.join(str(plan.get('quantity_estimated') or 'as the plan states').split())}",
               ("Hold-out data: " + (f"{w.get('start')} to {w.get('end')}" if w else "as the plan states")
                + ", kept unopened until the plan, its code and the hold-out data were registered together"
                + (f" on {lock['at'][:10]}" if lock else "") + ", then unblinded once" + (f" on {fin[-1]['at'][:10]}" if fin else "") + "."),
               ("What is reported, fixed in advance: the estimate and its interval, with no verdict." if is_estimate(plan) else
                f"Decision rule: {rule_in_words(plan)}."),
               "Before registration, a simulation check on synthetic data with the truth put in measured "
               + ("the estimate's interval" if is_estimate(plan) else "the rule") + " against criteria fixed "
               "when it first ran: " + "; ".join(c.lstrip("- ") for c in criteria_in_the_finding(plan, ev) if c.startswith("- ")) + "."]
    seed = study_seed(ev)
    if seed is not None:
        methods.append(f"The simulations were seeded ({seed}), so a rerun gives the same rates.")
    if is_estimate(plan):
        result = f"The estimate is {headline_words(hv)}; it is an estimate registered in advance, with no verdict." if hv else "No estimate was reported."
    else:
        outcomes = fin[-1]["data"].get("outcomes") or {}
        primary = next((r["id"] for r in items_of(plan) if r.get("role") == "primary"), None)
        result = ((f"The estimate is {headline_words(hv)}; " if hv else "")
                  + f"under the registered rule {primary} the result is {common.outcome_words(outcomes.get(primary, 'no result'))}.")
    results = [result]
    w_ev = result_written(ev)
    if w_ev and (study.d / RESULT_FILE).is_file():
        text = (study.d / RESULT_FILE).read_text(errors="replace").splitlines()
        means = next((ln for ln in text[text.index(next(x for x in text if x.startswith(STANDS))) + 1:] if ln.strip()), "")
        results.append(means)
        if CAVEATS_HEAD in text:
            cav = [ln[2:] for ln in text[text.index(CAVEATS_HEAD) + 1:] if ln.startswith("- ")]
            results.append("What could change this conclusion: " + " ".join(cav))
    figs = opening_figures(study, ev)
    pub = plan.get("published")
    cites = [c for c in pub if isinstance(c, dict)] if isinstance(pub, list) and not common.published_problems(pub) else []
    keys, seen = [], set()
    for c in cites:
        k, n = cite_key(c, 0), 0
        while k in seen:
            n += 1
            k = cite_key(c, n)
        seen.add(k)
        keys.append(k)
    return {"stamp": stamp, "methods": methods, "results": results, "figures": figs, "cites": list(zip(keys, cites)),
            "none": None if cites else ("No published work is cited: the plan's record of what is published "
                                        + ("says none was found or no search was to hand." if isinstance(pub, dict) else "holds none."))}


def write_paper_draft(study: Study, factory=None, out: Path | None = None) -> Path:
    """Write the paper draft beside the studies (paper-drafts/<STUDY>/): draft.md, draft.tex and references.bib. It never edits the finding."""
    ev = study.events()
    plan = study.plan()
    parts = paper_parts(study, plan, ev, factory)
    out = Path(out).resolve() if out else beside_the_studies(study, "paper-drafts")
    if out == study.d or out.is_relative_to(study.d):
        raise Refused("the paper draft never goes into the study: name a folder outside it")
    folder_to_write(out, "paper draft")
    cite_md = (" Published work bearing on the question: " + "; ".join(f"[{k}]" for k, _ in parts["cites"]) + ".") if parts["cites"] else ""
    md = [f"> **{parts['stamp']}**", "", f"# {plan['study']}: methods and results (a draft)", "", "## Methods", "",
          " ".join(parts["methods"]) + cite_md, "", "## Results", "", " ".join(parts["results"]), ""]
    md += [f"*Figure: {' '.join(str(f['caption']).split())}* (`{f['file']}` in the study)" for f in parts["figures"]] + ([""] if parts["figures"] else [])
    md += ["## References", ""] + ([f"- [{k}] {' '.join(str(c['cite']).split())}. <{str(c['link']).strip()}>" for k, c in parts["cites"]]
                                   or [parts["none"]])
    md += ["", f"> **{parts['stamp']}**", ""]
    (out / "draft.md").write_text("\n".join(md))
    cite_tex = (" Published work bearing on the question: \\cite{" + ",".join(k for k, _ in parts["cites"]) + "}.") if parts["cites"] else ""
    t = ["\\documentclass{article}", "\\usepackage{url}", f"\\title{{{tex(plan['study'])}: methods and results (a draft)}}", "\\date{}",
         "\\pagestyle{myheadings}", f"\\markright{{{tex(RUNNING_HEAD)}}}", "\\begin{document}", "\\maketitle",
         "\\thispagestyle{myheadings}", f"\\noindent\\textbf{{{tex(parts['stamp'])}}}", "", "\\section*{Methods}", tex(" ".join(parts["methods"])) + cite_tex,
         "", "\\section*{Results}", tex(" ".join(parts["results"]))]
    t += [f"\\par\\noindent Figure: {tex(f['caption'])} ({tex(f['file'])} in the study)." for f in parts["figures"]]
    t += ([] if parts["cites"] else ["", tex(parts["none"])])
    t += (["", "\\bibliographystyle{plain}", "\\bibliography{references}"] if parts["cites"] else []) + ["\\end{document}", ""]
    (out / "draft.tex").write_text("\n".join(t))
    bib = [f"% {parts['stamp']}"] + [bib_entry(k, c) for k, c in parts["cites"]]
    (out / "references.bib").write_text("\n\n".join(bib) + "\n")
    problems = tex_problems((out / "draft.tex").read_text())
    if problems:
        raise Refused("the LaTeX draft is not well formed: " + "; ".join(problems))
    return out


def cmd_paper_draft(study: Study, a) -> None:
    """Write the paper draft on demand: methods and results paragraphs as Markdown and LaTeX (.tex and .bib), citations only from the
    plan's record of what is published, every page stamped as a draft with its standing. It never edits the finding."""
    study.check_actor(a.by)
    study.check_writer(a.by)
    out = write_paper_draft(study, getattr(a, "factory", None), getattr(a, "out", None))
    built = ""
    for engine in ("tectonic", "pdflatex"):
        if shutil.which(engine) and not getattr(a, "no_compile", False):
            argv = [engine, "draft.tex"] if engine == "tectonic" else [engine, "-interaction=nonstopmode", "-halt-on-error", "draft.tex"]
            done = subprocess.run(argv, cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
            if engine == "pdflatex" and done.returncode == 0 and shutil.which("bibtex") and "@misc" in (out / "references.bib").read_text():
                subprocess.run(["bibtex", "draft"], cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
                for _ in range(2):  # the references, then their numbers in the text
                    done = subprocess.run(argv, cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
            built = f" {engine} compiled it: draft.pdf." if done.returncode == 0 else f" {engine} could not compile it (exit {done.returncode}); the .tex is well formed by the tool's test."
            break
    print(f"paper draft written: {out}/draft.md, draft.tex and references.bib, each stamped as a draft with its standing.{built} "
          "The finding is unchanged; the draft is yours to edit into a paper.")
