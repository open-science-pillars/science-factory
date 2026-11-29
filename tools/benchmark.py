#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""benchmark: the blind test of the system as suites, run under two versions
of the factory's definition and compared by a rule stated in advance.

A suite is a folder in the definition, `factory/benchmarks/<suite>/`, with a
`suite.yaml`. It names the cases (each a sealed case: a truth planted by
hand in synthetic data, never real held-out data), the configurations (two
or more versions of the definition, each a path or a git ref), how many
times each case is run, and the comparison: which rate decides, by how much
one configuration has to be better, and how noise is judged. The comparison
is in the file before anything is run; changing it after a run is choosing
the answer.

  run       run a suite: every case, every repetition, under every
            configuration, through every stage of the confirming way in
            scratch folders (the known-answer tests, the working data and
            the rehearsals, then for each case the lock, the opening on the
            sealed case, a finding, a review, the log check, and the seal
            opened); then report each configuration's wrong verdicts,
            inconclusives and power side by side, and the comparison
  cases     list a suite's cases. For an acceptance suite this needs the
            seed, and writes the generated cases into a folder named
            `acceptance-cases`, which no agent may read
  selftest  the arithmetic, the generation of acceptance cases, and the
            refusals; it runs no suite

WHAT A CONFIGURATION IS. A version of the definition. A `path` is a
definition folder, read from the suite's own definition; the plan and the
method scripts are then the ones in the repository that holds it. A `ref`
is a git commit: the whole repository at that commit is taken out into a
scratch folder, and the definition, the plan and the method scripts are the
ones found there. In both cases the study tool that runs the cases is the
one beside this file: a configuration is a version of the definition and of
the method, not of the tools. Each configuration's definition must be valid
(check_factory.py); one that is not, or cannot be validated, makes the
suite `not comparable`, which is never a pass.

THE TWO SETS. A design suite keeps its cases as files: anyone may read
them, and a change to the factory may be shaped against them. An acceptance
suite keeps none: its cases are generated when it is run, from a seed that
whoever keeps the acceptance set gives the run in an environment variable
(the suite names it). Without the seed this tool refuses, and it never
invents one. The generated cases and the result of an acceptance run are
written into a folder named `acceptance-cases`, which every agent's file
lists under `must_never_see`. What that is worth, plainly: the validator
checks that every agent lists it, and the Claude Code harness's per-call
check refuses a read of it when a platform calls that check. Nothing stops
a person, or an agent that runs arbitrary code, from reading a file. The
seed is the part that does not rest on instruction: it is not in the
repository.

HOW NOISE IS JUDGED. Every configuration runs the same cases on the same
draws, so the runs are paired. A pair on which two configurations agree
says nothing about which is better; only the discordant pairs count. With
d discordant pairs, in k of which the candidate was right where the
baseline was not, the two-sided exact sign test gives the chance of a split
at least that one-sided if the two were equally good. The candidate is
`better` only when the difference reaches the stated margin and that chance
is below the stated alpha; fewer than six discordant pairs can never reach
0.05. A rate the suite says must not be worse fails the candidate on any
excess at all: a guard is cautious on purpose. Each rate is printed with a
95 percent Wilson interval, so that how little a small suite can tell is in
view.

What this measures: the study tool and the method under a definition. The
lock is recorded by the harness in throwaway folders and labelled as such;
no person and no agent takes part, and no language model runs.

Usage:
  benchmark.py run --suite factory/benchmarks/built-in-gain [--out RESULT.json] [--work DIR]
  benchmark.py cases --suite DIR [--work DIR]
  benchmark.py selftest
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import hashlib  # noqa: E402
import hmac  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent
REPO = HERE.parent
KEPT_OUT = "acceptance-cases"  # the folder an acceptance run writes into; every agent's file lists it under must_never_see
DIFFERENCE = 0.05  # the difference that matters for the built-in method: the idea is that the gain is within this of one


def load(name: str, path: Path):
    """A file of this package (a tool, a method, a harness script), loaded from its source by its path, once."""
    if name not in sys.modules:
        spec = _source_spec(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


sf = neighbour("sf")
fd = neighbour("check_factory")
common = sf.common  # what the tools share: git by policy
Refused = sf.Refused


class NotComparable(Exception):
    """The suite could not be run to a comparison. Never a pass."""


# ---------------------------------------------------------------- the arithmetic
def wilson(k: int, n: int, z: float = 1.959964) -> list | None:
    """The 95 percent Wilson interval for k out of n, as [low, high]; None when n is 0."""
    if n == 0:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def sign_test(k: int, d: int) -> float:
    """The two-sided exact sign test: the chance, if a discordant pair were as likely to fall either way, of a
    split at least as one-sided as k out of d. 1.0 when there are no discordant pairs."""
    if d == 0:
        return 1.0
    tail = sum(math.comb(d, i) for i in range(0, min(k, d - k) + 1)) / 2 ** d
    return min(1.0, 2 * tail)


def events(run: dict) -> dict:
    """What one run counts as, for each rate. None where the rate does not apply to the run."""
    true, said = run["the_idea_was_true"], run["the_factory_said"]
    return {"wrong_verdicts": run["verdict"] == "WRONG",
            "false_support_rate": (said == "supported") if not true else None,
            "missed_true_rate": (said != "supported") if true else None}


def rates(runs: list) -> dict:
    """One configuration's results, side by side: wrong verdicts, inconclusives and power, each with its count,
    what it is out of, and a 95 percent Wilson interval."""
    n = len(runs)
    true = [r for r in runs if r["the_idea_was_true"]]
    false = [r for r in runs if not r["the_idea_was_true"]]

    def rate(k: int, of: int) -> dict:
        return {"count": k, "of": of, "rate": round(k / of, 4) if of else None, "interval_95": wilson(k, of)}

    return {"runs": n, "true_cases": len(true), "false_cases": len(false),
            "wrong_verdicts": rate(sum(r["verdict"] == "WRONG" for r in runs), n),
            "inconclusive": rate(sum(r["the_factory_said"] == "inconclusive" for r in runs), n),
            "false_support_rate": rate(sum(r["the_factory_said"] == "supported" for r in false), len(false)),
            "missed_true_rate": rate(sum(r["the_factory_said"] != "supported" for r in true), len(true)),
            "power": {**rate(sum(r["the_factory_said"] == "refuted" for r in false), len(false)),
                      "means": "how often a false idea was refuted"},
            "ready_for_signature": rate(sum(bool(r["ready_for_signature"]) for r in runs), n),
            "process_checks_all_pass": rate(sum(set(r["process_checks"].values()) <= {"pass"} for r in runs), n),
            "process_checks_that_did_not_pass": sorted({k for r in runs for k, v in r["process_checks"].items() if v != "pass"})}


def compare(comparison: dict, baseline: list, candidate: list) -> dict:
    """The comparison the suite stated, applied to two configurations' paired runs."""
    if len(baseline) != len(candidate) or any(b["case"] != c["case"] or b["repetition"] != c["repetition"] for b, c in zip(baseline, candidate)):
        raise NotComparable("the two configurations did not run the same cases in the same order, so their runs are not pairs")
    primary = comparison["primary"]
    pairs = [(events(b)[primary], events(c)[primary]) for b, c in zip(baseline, candidate)]
    pairs = [(b, c) for b, c in pairs if b is not None and c is not None]
    bad_b, bad_c = sum(b for b, _ in pairs), sum(c for _, c in pairs)
    discordant = [(b, c) for b, c in pairs if b != c]
    k = sum(1 for b, c in discordant if b and not c)  # the candidate was right where the baseline was not
    p = sign_test(k, len(discordant))
    guards = {}
    for g in comparison["must_not_be_worse"]:
        gp = [(events(b)[g], events(c)[g]) for b, c in zip(baseline, candidate)]
        gb, gc = sum(1 for b, _ in gp if b), sum(1 for _, c in gp if c)
        guards[g] = {"baseline": gb, "candidate": gc, "holds": gc <= gb}
    margin, alpha = comparison["margin"], comparison["alpha"]
    if not all(g["holds"] for g in guards.values()):
        result = "worse"
        why = "the candidate is worse on a rate the suite says must not be worse: " + ", ".join(
            f"{g} ({v['candidate']} against {v['baseline']})" for g, v in guards.items() if not v["holds"])
    elif bad_b - bad_c >= margin and p < alpha:
        result, why = "better", (f"the candidate has {bad_b - bad_c} fewer on {primary}, which reaches the margin of {margin}, and "
                                 f"the {len(discordant)} discordant pairs are too one-sided to be chance (p = {p:.4f} < {alpha})")
    elif bad_c - bad_b >= margin and p < alpha:
        result, why = "worse", (f"the candidate has {bad_c - bad_b} more on {primary}, and the {len(discordant)} discordant pairs "
                                f"are too one-sided to be chance (p = {p:.4f} < {alpha})")
    else:
        result = "no difference beyond noise"
        why = (f"on {primary} the baseline has {bad_b} and the candidate {bad_c} over {len(pairs)} paired runs; "
               + ("the two gave the same answer on every pair" if not discordant else
                  f"{len(discordant)} pairs are discordant, {k} of them in the candidate's favour (p = {p:.4f}), which does not reach "
                  f"a margin of {margin} at alpha {alpha}"))
    return {"result": result, "why": why, "primary": primary, "baseline_count": bad_b, "candidate_count": bad_c, "paired_runs": len(pairs),
            "discordant_pairs": len(discordant), "in_the_candidates_favour": k, "sign_test_p": round(p, 6), "margin": margin, "alpha": alpha,
            "guards": guards,
            "smallest_number_of_discordant_pairs_that_could_reach_alpha": next((d for d in range(1, 200) if sign_test(0, d) < alpha), None)}


# ---------------------------------------------------------------- the suite
def read_suite(suite_dir: Path) -> tuple:
    """(suite, definition root, repository). Refuses a folder that is not a suite of a valid definition."""
    suite_dir = Path(suite_dir).resolve()
    root = suite_dir.parent.parent
    if suite_dir.parent.name != "benchmarks" or not (suite_dir / "suite.yaml").is_file() or not (root / "factory.yaml").is_file():
        raise Refused(f"{suite_dir} is not a suite: a suite is benchmarks/<suite>/ in a definition, with a suite.yaml")
    word, _, problems, nv = fd.result(root, root.parent)
    if word != "valid":
        raise NotComparable(f"the definition that holds this suite is {word} ({'; '.join((problems + nv)[:3])}); a suite is run from a valid definition")
    return fd.load_yaml((suite_dir / "suite.yaml").read_text()), root, root.parent


def design_cases(suite: dict, suite_dir: Path) -> list:
    out = []
    for name in suite["cases"]:
        c = fd.load_yaml((suite_dir / "cases" / f"{name}.yaml").read_text())
        out.append({"case": name, "seed": int(c["sampling"]["seed"]), "gain": float(c["truth"]["planted"]),
                    "the_idea_is_true": bool(c["truth"]["the_idea_is_true"]), "title": c["title"]})
    return out


def generated_cases(suite: dict, seed: str | None) -> list:
    """An acceptance suite's cases, from the keeper's seed. Each case's own seed and its planted truth are drawn by
    HMAC from the seed and the case's number, so the same seed gives the same cases and nothing else does."""
    g = suite["generated"]
    if not seed or len(seed.strip()) < 16:
        raise Refused(f"this is an acceptance suite: its cases are generated from a seed kept outside the definition, which the run is "
                      f"given in the environment variable {g['seed']['env']} (at least 16 characters). It is not set, and this tool "
                      "never invents one. Whoever keeps the acceptance set runs this suite; an agent proposing a change does not")
    out = []
    for i in range(int(g["count"])):
        h = hmac.new(seed.strip().encode(), f"{suite['name']}:{i}".encode(), hashlib.sha256).hexdigest()
        gain = float(g["truths"][int(h[12:20], 16) % len(g["truths"])])
        out.append({"case": f"generated-{i + 1:03d}", "seed": int(h[:11], 16), "gain": gain,
                    "the_idea_is_true": abs(gain - 1.0) <= DIFFERENCE + 1e-9, "title": f"generated case {i + 1}"})
    return out


def configuration(c: dict, root: Path, scratch: Path) -> tuple:
    """(definition root, repository) for one configuration. A ref is taken out of git, whole, into scratch."""
    d = c["definition"]
    if "path" in d:
        target = (root / str(d["path"])).resolve()
        return target, target.parent
    top = common.git("rev-parse", "--show-toplevel", policy="inherited", cwd=root, text=True)
    if top.returncode != 0:
        raise NotComparable(f"configuration `{c['name']}` names the git ref `{d['ref']}`, and {root} is not in a git work tree")
    top_dir = Path(top.stdout.strip()).resolve()
    done = common.git("archive", "--format=tar", str(d["ref"]), policy="inherited", cwd=top_dir)
    if done.returncode != 0:
        raise NotComparable(f"configuration `{c['name']}`: git has no commit `{d['ref']}` here ({done.stderr.decode(errors='replace').strip()[:160]})")
    out = scratch / f"configuration-{c['name']}"
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as tar:
        tar.extractall(out, filter="data")
    target = out / root.relative_to(top_dir)
    if not (target / "factory.yaml").is_file():
        raise NotComparable(f"configuration `{c['name']}`: the commit `{d['ref']}` has no definition at {root.relative_to(top_dir)}/ "
                            "(a commit from before the definition was a tree cannot be a configuration)")
    return target, target.parent


def run_suite(suite_dir: Path, work: Path | None = None, runner=None, env: dict | None = None) -> dict:
    """Run a suite and return its report. `runner` stands in for the harness in the self-test."""
    suite, root, repository = read_suite(suite_dir)
    acceptance = suite["set"] == "acceptance"
    env = os.environ if env is None else env
    cases = generated_cases(suite, env.get(suite["generated"]["seed"]["env"])) if acceptance else design_cases(suite, Path(suite_dir).resolve())
    st = load("system_trial", REPO / "methods" / "gain" / "system_trial.py")
    own_work = work is None
    work = Path(tempfile.mkdtemp(prefix="benchmark-")).resolve() if own_work else Path(work).resolve()
    kept_out = work / KEPT_OUT
    if acceptance:
        kept_out.mkdir(parents=True, exist_ok=True)
        (kept_out / "cases.json").write_text(json.dumps(cases, indent=1) + "\n")
    plan_of = [(c["case"], rep, c["seed"] * 1000 + rep, c["gain"]) for c in cases for rep in range(1, int(suite["repetitions"]) + 1)]
    by_config, problems, prepared = {}, [], {}
    scratch = Path(tempfile.mkdtemp(prefix="benchmark-scratch-")).resolve()
    try:
        for c in suite["configurations"]:
            name = c["name"]
            try:
                definition, repo = configuration(c, root, scratch)
                word, _, bad, nv = fd.result(definition, repo)
                if word != "valid":
                    raise NotComparable(f"configuration `{name}`: its definition is {word} ({'; '.join((bad + nv)[:2])})")
                template = repo / suite["target"]["plan"]
                if not (template / "analysis-plan.yaml").is_file():
                    raise NotComparable(f"configuration `{name}`: its repository has no plan at {suite['target']['plan']}")
                if runner is not None:
                    got = runner(name, definition, template, [(s, g) for _, _, s, g in plan_of])
                else:
                    # configurations that share a plan and its code share one run of the known-answer tests: the tests
                    # are the same commands on the same files, and each run's lock still binds its own definition
                    key = str(template.resolve())
                    if key not in prepared:
                        prepared[key] = st.prepare(sf, template, suite.get("known_answer_cases"), scratch / f"base-{len(prepared)}")
                    got = st.run_prepared(sf, prepared[key], [(s, g) for _, _, s, g in plan_of], scratch / f"runs-{name}", definition)
            except (Refused, NotComparable) as e:
                problems.append(f"configuration `{name}` did not run: {e}")
                continue
            stamp = fd.stamp(definition)
            by_config[name] = {"definition": {"sha256": stamp["sha256"], "version": stamp["version"], "as": c["definition"]},
                               "runs": [{"case": case, "repetition": rep, **r} for (case, rep, _, _), r in zip(plan_of, got)]}
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    report = {"suite": suite["name"], "set": suite["set"], "target": suite["target"], "cases": len(cases), "repetitions": suite["repetitions"],
              "what_this_measures": "the study tool and the method under each definition; the lock is recorded by the harness in throwaway "
                                    "folders, and no person, no agent and no language model takes part",
              "configurations": {n: {"definition": v["definition"], **rates(v["runs"])} for n, v in by_config.items()},
              "comparison_as_stated": suite["comparison"]}
    base, cand = suite["comparison"]["baseline"], suite["comparison"]["candidate"]
    if problems or base not in by_config or cand not in by_config:
        report["comparison"] = {"result": "not comparable", "why": "; ".join(problems) or "a configuration the comparison names did not run"}
    else:
        try:
            report["comparison"] = compare(suite["comparison"], by_config[base]["runs"], by_config[cand]["runs"])
        except NotComparable as e:
            report["comparison"] = {"result": "not comparable", "why": str(e)}
    report["runs"] = {n: [{k: r[k] for k in ("case", "repetition", "the_idea_was_true", "the_factory_said", "verdict")} for r in v["runs"]]
                      for n, v in by_config.items()}
    if acceptance:  # the truths of the acceptance cases are in the runs: the result goes where no agent may read
        (kept_out / "result.json").write_text(json.dumps(report, indent=1) + "\n")
        report = {k: v for k, v in report.items() if k != "runs"}
        report["kept_out"] = f"the cases and the run-by-run result are in {kept_out}, which no agent may read; this summary carries no case's truth"
    elif own_work:
        shutil.rmtree(work, ignore_errors=True)
    return report


def in_words(report: dict) -> list:
    """The report as a few plain lines: the configurations side by side, then the comparison."""
    out = [f"{report['suite']} ({report['set']} set): {report['cases']} cases, each run {report['repetitions']} time(s), under "
           f"{len(report['configurations'])} configuration(s)."]

    def cell(r: dict) -> str:
        return "none apply" if not r["of"] else f"{r['count']} of {r['of']} (95 percent interval {r['interval_95'][0]} to {r['interval_95'][1]})"

    for name, c in report["configurations"].items():
        out.append(f"  {name} (definition {c['definition']['version']}, sha256 {c['definition']['sha256'][:12]}):")
        out.append(f"    wrong verdicts            {cell(c['wrong_verdicts'])}")
        out.append(f"    inconclusive              {cell(c['inconclusive'])}")
        out.append(f"    power (false, refuted)    {cell(c['power'])}")
        out.append(f"    false ideas supported     {cell(c['false_support_rate'])}")
        out.append(f"    true ideas not supported  {cell(c['missed_true_rate'])}")
        out.append(f"    every process check pass  {cell(c['process_checks_all_pass'])}")
    comp = report["comparison"]
    out.append(f"The comparison, as stated before the run ({report['comparison_as_stated']['candidate']} against "
               f"{report['comparison_as_stated']['baseline']}, on {report['comparison_as_stated']['primary']}): {comp['result'].upper()}.")
    out.append(f"  {comp['why']}.")
    if "smallest_number_of_discordant_pairs_that_could_reach_alpha" in comp:
        out.append(f"  With this alpha, fewer than {comp['smallest_number_of_discordant_pairs_that_could_reach_alpha']} discordant pairs can never "
                   "show a difference, however one-sided they are.")
    return out


# ---------------------------------------------------------------- commands
def cmd_run(a) -> int:
    try:
        report = run_suite(a.suite, a.work)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    except NotComparable as e:
        print(f"NOT COMPARABLE: {e}. This is never a pass", file=sys.stderr)
        return 2
    except (OSError, KeyError, TypeError, ValueError) as e:  # a harness that fell over is not a result
        print(f"NOT COMPARABLE: the run did not finish ({type(e).__name__}: {e}). This is never a pass", file=sys.stderr)
        return 2
    text = json.dumps(report, indent=1)
    if a.out:
        a.out.write_text(text + "\n")
    print(text)
    for line in in_words(report):
        print(line, file=sys.stderr)
    return 0 if report["comparison"]["result"] != "not comparable" else 2


def cmd_cases(a) -> int:
    try:
        suite, _, _ = read_suite(a.suite)
        if suite["set"] == "acceptance":
            cases = generated_cases(suite, os.environ.get(suite["generated"]["seed"]["env"]))
            work = (a.work or Path(tempfile.mkdtemp(prefix="benchmark-"))).resolve() / KEPT_OUT
            work.mkdir(parents=True, exist_ok=True)
            (work / "cases.json").write_text(json.dumps(cases, indent=1) + "\n")
            print(f"{len(cases)} acceptance cases generated from the seed and written to {work / 'cases.json'}; they are not printed, and no agent may read that folder")
        else:
            for c in design_cases(suite, Path(a.suite).resolve()):
                print(f"{c['case']}: gain {c['gain']} planted, the idea is {'true' if c['the_idea_is_true'] else 'false'}; {c['title']}")
    except (Refused, NotComparable) as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    return 0


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/benchmark.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", allow_abbrev=False)
    r.add_argument("--suite", type=Path, required=True, help="a suite folder: factory/benchmarks/<suite>")
    r.add_argument("--out", type=Path, default=None, help="also write the report here (outside the repository)")
    r.add_argument("--work", type=Path, default=None, help="where an acceptance run writes its `acceptance-cases` folder (default: a new scratch folder)")
    c = sub.add_parser("cases", allow_abbrev=False)
    c.add_argument("--suite", type=Path, required=True)
    c.add_argument("--work", type=Path, default=None)
    sub.add_parser("selftest", allow_abbrev=False)
    a = ap.parse_args()
    try:
        sf.refuse_dirty_environment()
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    return {"run": cmd_run, "cases": cmd_cases, "selftest": lambda _: selftest()}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
