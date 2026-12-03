# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Run the exploring loop and the knowledge loop end to end on the stand-alone example, and check each step.

Nothing here needs another repository or the network: the record is
examples/stand-alone/record-2024.json (synthetic, with a simulation) and
the knowledge base is the wiki in openwiki/. The work is done in a scratch
folder outside the repository, made fresh on every run. It is left in
place and its path is printed, with a short list of what is in it, so
that a newcomer can open an exploratory study and a study and see what each
looks like on disk. Nothing is written into the repository.

What this is and is not. It is the tools, driven from the command line the
way a role would drive them, with each step checked. No agent runs in
it and no language model: it shows that the loops hold together and that
the refusals refuse, and the checks workflow runs it. Its last part takes
a study of its own (a system trial on a synthetic record, with this
repository's own method) through every stage a tool can take, and stops
where the next step is a person's: the registration. What agents do with the
same tools is the optional demo in examples/baton-rouge.

  uv run examples/stand-alone/run.py            run, check, and print where the output is
  uv run examples/stand-alone/run.py --remove   run, check, and remove the output
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
# uv refuses a setting of its own that is set and empty (UV_NATIVE_TLS=, for one) before it runs anything: the commands
# below are given the environment without such a setting, as the tools give the scripts they run
QUIET_ENV = {k: v for k, v in os.environ.items() if not (k.startswith("UV_") and not v.strip())}
QUIET_ENV.setdefault("SF_GIVEN_SEED", "4721093386")  # a worked example gives the same result on every run; its registration request says the seed was given
GAIN_PUT_IN, CLOSE_ENOUGH = 1.03, 0.02   # the answer the record was made with (make_record.py), and how near counts
MODEL = "stand-alone-run/no-model"       # what this script's events carry where a model's name would stand: no model runs in it


def _common():
    """tools/common.py, read from its source: the one reading of a request's layered top (its summary, the check that it reads at a glance)."""
    import importlib.util
    sys.dont_write_bytecode = True  # nothing is left beside the tools
    spec = importlib.util.spec_from_file_location("sf_common_for_the_example", ROOT / "tools" / "common.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sf_common = _common()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--keep", action="store_true", help="the output is kept by default; this option is still taken and changes nothing")
    ap.add_argument("--remove", action="store_true", help="remove the scratch folder when the run is over")
    a = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="stand-alone-")).resolve()
    steps = []
    # your own layer of the settings (factory version 0.52.0, docs/SETTINGS.md) is a folder in the scratch folder, never yours
    QUIET_ENV["SCIENCE_FACTORY_HOME"] = str(work / "your-settings")

    def ran(command: list, expect: int = 0, answer: bool = False) -> str:
        """Run one command. What it prints and what it says on standard error are both returned, for reading a refusal;
        with `answer` only what it prints is returned, because that alone is the tool's answer: the launcher may add a
        warning of its own on standard error (uv does, for a deprecated setting), and a warning is not part of the answer."""
        done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=QUIET_ENV)
        if done.returncode != expect:
            raise AssertionError(f"`{' '.join(str(x) for x in command[:6])} ...` ended {done.returncode}, expected {expect}:\n{(done.stdout + done.stderr)[-800:]}")
        return done.stdout if answer else done.stdout + done.stderr

    def tool(name: str, *args, expect: int = 0, answer: bool = False, model: str | None = MODEL) -> str:
        """One command of a tool. Every event an agent writes names the model that wrote it, so a command that acts
        as an agent is given `--model`; here it says that no model ran."""
        args = [str(x) for x in args]
        if model and "--by" in args and args[args.index("--by") + 1].startswith("agent:"):
            at = args.index("--by") + 2  # beside --by, and so before any `--` that begins an analysis's own command
            args[at:at] = ["--model", model]
        return ran(["uv", "run", str(ROOT / "tools" / name), *args], expect, answer)

    def step(name: str, cond) -> None:
        steps.append((name, bool(cond)))
        if not cond:
            raise AssertionError(name)

    try:
        x = work / "explorations" / "EXPLORATION-A"
        studies, queue, wiki = work / "studies", work / "knowledge-queue", ROOT / "openwiki"
        data = work / "data" / "record-2024.json"
        data.parent.mkdir(parents=True)
        shutil.copyfile(HERE / "record-2024.json", data)
        request = work / "request.md"
        request.write_text("# Request\n\nHow closely does the second sensor follow the reference, and where does it not? Only 2024 has been looked at.\n")
        me, reviewer, coordinator, curator = "agent:analyst-a", "agent:review-a", "agent:coordinating-a", "agent:curating-a"
        E = ("--exploration", x)

        step("a warning on standard error beside a tool's answer does not break reading the answer",
             json.loads(ran([sys.executable, "-c", "import sys; print('{\"stage\": \"held-out\"}'); print('warning: a launcher grumbles', file=sys.stderr)"],
                            answer=True))["stage"] == "held-out")

        # the factory itself: its factory is a tree of files, and a tool says whether the tree is valid
        said = tool("check_factory.py")
        step("the factory (factory/) is valid, and the validator says what it cannot check",
             "check-factory: VALID" in said and "what this tool cannot check" in said)

        # before work: what is known, from the wiki in openwiki/, and only that
        out = tool("knowledge.py", "about", "--question", "How closely does the second sensor follow the reference?", "--wiki", wiki)
        step("the wiki answers with the pages that bear on the question, none of them signed",
             "compare-changes-not-levels.md" in out and "flagged-readings.md" in out and "NOT SIGNED" in out and "SIGNED by" not in out)

        # data is held out first
        step("a start that holds nothing out is refused: it names a proposal of the held-out data, or why nothing can be held out",
             "says what it holds out before it analyses" in tool("explore.py", "start", *E, "--id", "EXPLORATION-A", "--by", me,
                                                              "--question", "How closely does the second sensor follow the reference?",
                                                              "--request", request, "--subject", "record=two-sensor,sensor=second", expect=2))
        # the held-out data is proposed by the analyst from metadata only, before the exploratory study starts
        proposal = x / "held-out-data.yaml"
        propose = ("held_out.py", "propose", "--kind", "later-period", "--from", "2025-01-01", "--until", "2025-12-31",
                   "--what", "the whole of 2025, every pass of the second sensor and the reference",
                   "--why", "the request says only 2024 has been looked at, and the same two sensors keep running in 2025",
                   "--unfair", "a change of either sensor or of its processing at the turn of the year; the wiki page names none",
                   "--by", me, "--studies", studies)
        step("the held-out data is proposed from metadata only: the record's own data file, offered as metadata, is refused",
             "this looks like data" in tool(*propose, "--metadata", data, "--out", work / "refused.yaml", expect=2))
        said = tool(*propose, "--metadata", HERE / "stac" / "collection.json", "--out", proposal)
        step("the proposal says in words which data, why, what would make it unfair and how large a test it allows, from the metadata",
             all(w in said for w in ("A later period.", "**Why it suits the question.**", "**What would make it unfair.**",
                                     "Hold-out: 12 items, 52 observations", "Not computed here")))
        tool("explore.py", "start", *E, "--id", "EXPLORATION-A", "--by", me, "--question", "How closely does the second sensor follow the reference?",
             "--request", request, "--subject", "record=two-sensor,sensor=second", "--working", "the 2024 record", "--working-window", "2024-01-01:2024-12-31",
             "--working-data", data.parent, "--boundary-from", wiki / "the-two-sensor-record.md", "--held-out-data", proposal)
        fit = work / "fit.yaml"
        fit.write_text(yaml.safe_dump({"answer_is": "checkable", "data_at_hand": "yes", "mostly": "computation",
                                       "person_must_supply": "what the scientist has already looked at, and the difference that matters",
                                       "verdict": "fit-with-a-person-steering", "why": "the gain is a number a rule can test; which readings to trust needs someone who knows the gauge",
                                       "model_may_already_know": "the record is synthetic and made for this run, so no model can know it from training",
                                       "taste_needed": "someone who knows what a degraded flag means at low stage, and which result would be unremarkable"}))
        tool("explore.py", "fit", *E, "--by", coordinator, "--file", fit)
        step("before any analysis the coordinating agent writes a fit note: a verdict and what the work needs from a person, shown in status as advice",
             "Fits agents, with you steering" in json.loads(tool("explore.py", "status", *E, answer=True))["fit"])
        step("the exploratory study holds out exactly what was proposed, and its log binds the proposal by checksum",
             json.loads(x.joinpath("exploration-log.jsonl").read_text().splitlines()[0])["data"]["held_out"]["held_out_data"]["sha256"]
             == hashlib.sha256(proposal.read_bytes()).hexdigest())
        step("before data is held out only knowledge was read, and the page the boundary came from is in the log by checksum",
             json.loads(x.joinpath("exploration-log.jsonl").read_text().splitlines()[0])["data"]["held_out"]["boundary_read_from"][0]["path"].endswith("the-two-sensor-record.md"))
        record = [json.loads(ln) for ln in (studies / "unblindings.jsonl").read_text().splitlines()]
        step("what is held out and what is explored are both in the record beside the studies",
             {ln["kind"] for ln in record} == {"held-out", "explored"})
        analysis = ("run", *E, "--by", me, "--why")
        gain_script = str(HERE / "analyses" / "gain.py")
        step("an analysis before the knowledge is listed is refused", "run `known` first" in tool("explore.py", *analysis, "the gain", "--", "uv", "run", gain_script, data, expect=2))
        tool("explore.py", "known", *E, "--by", me, "--wiki", wiki)
        step("listing is not reading: an analysis is refused until a page is recorded as read",
             "none is recorded as read" in tool("explore.py", *analysis, "the gain", "--", "uv", "run", gain_script, data, expect=2))
        # one page is named the way `known` prints it (repository/wiki/page), the other by its file
        tool("explore.py", "read", *E, "--by", me, "--concept", f"{ROOT.name}/openwiki/compare-changes-not-levels.md",
             "--takes", "rules out a level difference; rules in a gain with an intercept")
        tool("explore.py", "read", *E, "--by", me, "--concept", wiki / "flagged-readings.md",
             "--takes", "warns that a degraded reading can steer the gain; leave them out and give it both ways")

        step("an agent that does not say which model it is cannot write to the log",
             "names the model that wrote it" in tool("explore.py", "note", *E, "--by", me, "--kind", "missing", "--about", "x", "--text", "y", expect=2, model=None))

        # analyses, the sandbox, choices, a note
        out_all = tool("explore.py", *analysis, "the gain with every reading", "--", "uv", "run", gain_script, data)
        out_screened = tool("explore.py", *analysis, "the gain with degraded readings left out", "--", "uv", "run", gain_script, data, "--exclude-flag-at-or-above", "2")
        gain_all = float(re.search(r"gain (\d+\.\d+)", out_all).group(1))
        gain = float(re.search(r"gain (\d+\.\d+)", out_screened).group(1))
        step(f"the exploring comes close to the answer the record was made with (found {gain}, put in {GAIN_PUT_IN})", abs(gain - GAIN_PUT_IN) <= CLOSE_ENOUGH)
        step("without the screen the gain is further from it, as the wiki page warns", abs(gain_all - GAIN_PUT_IN) > abs(gain - GAIN_PUT_IN))
        later = work / "scratch" / "record-2025.json"
        later.parent.mkdir()
        subprocess.run(["uv", "run", str(HERE / "make_record.py"), "--year", "2025", "--out", str(later)], check=True, capture_output=True, env=QUIET_ENV)
        step("an analysis that names the held-out year is refused, and the refusal is logged",
             "held out" in tool("explore.py", *analysis, "peek at the next year", "--", "uv", "run", gain_script, later, expect=2)
             and json.loads(x.joinpath("exploration-log.jsonl").read_text().splitlines()[-1])["kind"] == "analysis.refused")
        step("an analysis that reaches the held-out year through its folder, a pattern or a word after `=` is refused too",
             "names a folder" in tool("explore.py", *analysis, "peek through the folder", "--", "uv", "run", gain_script, later.parent, expect=2)
             and "holds a pattern" in tool("explore.py", *analysis, "peek through a pattern", "--", "uv", "run", gain_script, later.parent / "record-*.json", expect=2)
             and "held out" in tool("explore.py", *analysis, "peek after an equals sign", "--", "uv", "run", gain_script, f"--data={later}", expect=2))
        shutil.rmtree(later.parent)
        plot = str(ROOT / "factory" / "agents" / "analyst" / "skills" / "explore-a-record" / "scripts" / "plot_xy.py")
        tool("explore.py", *analysis, "a picture: what is left of the second sensor after its straight line on the reference, coloured by flag",
             "--", "uv", "run", plot, data, "--x", "reference", "--y", "sensor", "--color", "flag", "--label", "time", "--residual", "--out", "figures/residual.svg")
        output_record = json.loads((x / "output-records" / "A-003.json").read_text())
        step("an analysis that draws a figure has it in its output record by checksum, and the launcher's warnings are not in its output",
             [f["file"] for f in output_record["figures"]] == ["figures/residual.svg"] and (x / "figures" / "residual.svg").read_text().startswith("<svg")
             and "warning:" not in (x / "output-records" / "A-003.out.txt").read_text())
        tool("explore.py", "choice", *E, "--by", me, "--choice", "leave out readings flagged 2", "--alternative", "keep every reading",
             "--rests-on", "the wiki page on flagged readings (not signed) and A-001 against A-002", "--analysis", "A-002")
        tool("explore.py", "note", *E, "--by", me, "--kind", "missing", "--about", "the flagged-readings page",
             "--text", f"Seen while exploring: with every reading the gain is {gain_all}, with degraded readings out it is {gain}; one degraded reading is far off.",
             "--evidence", "output-records/A-002.json")

        # the preliminary result, the review, the end, the hand-over
        preliminary_result = {"estimate": {"none": "the analysis fits the gain by least squares and gives no interval for it, so there is no estimate with an interval yet"},
                "summary": {"seems_true": f"In 2024 the second sensor seems to track the reference, with a gain of {gain:.4f} once degraded readings are left out.",
                            "how_strong": "Three analyses of one year of one pair of sensors, with the flag screen chosen after the first analysis.",
                            "cannot_settle": "Whether the gain holds in 2025, which was held out, or for any other pair of sensors."},
                "what_seems_true": f"With degraded readings left out, the second sensor seems to follow the reference with a gain of {gain:.4f} over 2024.",
                "how_it_was_found": "Read the wiki pages, fitted the gain with an intercept with and without the flag screen.",
                "evidence": ["A-001", "A-002", "A-003"],
                "figures": [{"file": "figures/residual.svg", "shows": "what is left of the second sensor after its straight line on the reference, coloured by flag"}],
                "choices_that_would_change_it": [{"choice": "CHOICE-001", "how": f"keeping every reading gives {gain_all:.4f}"}],
                "choices_that_would_not": [], "pitfalls": ["a level difference is mostly the mounting offset (wiki page, not signed)"],
                "proposed_plan": {"question": "Over 2025, is the gain of the second sensor on the reference within five percent of one?",
                                  "quantity_estimated": "the gain, with an interval", "difference_that_matters": "five percent, proposed; nobody has stated one",
                                  "rule_sketch": "supported if the interval lies inside 0.95 to 1.05, refuted if wholly outside, otherwise inconclusive"}}
        preliminary_result_file = x / "preliminary-result.yaml"
        preliminary_result_file.write_text(yaml.safe_dump(preliminary_result, sort_keys=False))
        step("a preliminary result is refused until whoever coordinates has named the reviewer, and the explorer cannot name one",
             "no reviewer is named" in tool("explore.py", "preliminary-result", *E, "--by", me, "--file", preliminary_result_file, expect=2)
             and "did part of this exploratory study" in tool("explore.py", "reviewer", *E, "--by", me, "--reviewer", reviewer, expect=2))
        tool("explore.py", "reviewer", *E, "--by", coordinator, "--reviewer", reviewer)
        step("a preliminary result whose choice would change the answer is refused until the scientist has been asked that judgement call",
             "is the scientist's call" in tool("explore.py", "preliminary-result", *E, "--by", me, "--file", preliminary_result_file, expect=2))
        call = work / "judgement-call.yaml"
        call.write_text(yaml.safe_dump({
            "choices": ["CHOICE-001"], "question": "Should the readings flagged degraded be left out of the gain?",
            "why_it_decides": f"with every reading the gain is {gain_all:.4f}, with degraded readings out it is {gain:.4f}",
            "options": [{"option": "leave them out", "effect_on_the_answer": f"the gain is {gain:.4f}"},
                        {"option": "keep every reading", "effect_on_the_answer": f"the gain is {gain_all:.4f}, further from one"}]}))
        tool("explore.py", "ask-the-scientist", *E, "--by", coordinator, "--file", call)
        tool("explore.py", "told-the-agent", *E, "--by", coordinator, "--about", "judgement-call", "--call", "CALL-001", "--told-by", "a scientist",
             "--in-words", "Leave the degraded readings out; that flag means the sensor was fouled.", "--chose", "leave them out")
        step("the coordinating agent puts the call in plain words, with what the fit note said the work needs, and records the answer in "
             "the scientist's words", "degraded flag means at low stage" in (x / "judgement" / "CALL-001.md").read_text()
             and json.loads(tool("explore.py", "status", *E, answer=True))["judgement_calls"][0]["answered"])
        bad = dict(preliminary_result, what_seems_true=preliminary_result["what_seems_true"].replace(f"{gain:.4f}", "1.2345"))
        preliminary_result_file.write_text(yaml.safe_dump(bad, sort_keys=False))
        step("a preliminary result that quotes a number no analysis printed is refused", "1.2345" in tool("explore.py", "preliminary-result", *E, "--by", me, "--file", preliminary_result_file, expect=2))
        bad = dict(preliminary_result, what_seems_true=preliminary_result["what_seems_true"].replace("With degraded readings left out", "On the unflagged readings"))
        preliminary_result_file.write_text(yaml.safe_dump(bad, sort_keys=False))
        step("a preliminary result that calls readings unflagged when their flag has a value is refused, with the words to use",
             "flag's value" in tool("explore.py", "preliminary-result", *E, "--by", me, "--file", preliminary_result_file, expect=2))
        preliminary_result_file.write_text(yaml.safe_dump(preliminary_result, sort_keys=False))
        tool("explore.py", "preliminary-result", *E, "--by", me, "--file", preliminary_result_file)
        recorded = json.loads((x / "preliminary-result.json").read_text())
        step("the preliminary result says it is exploring and is not a finding", "not a finding" in (x / "preliminary-result.md").read_text() and recorded["tried"]["analyses"] == 3)
        step("the preliminary result shows what the scientist told the agent", "the sensor was fouled" in (x / "preliminary-result.md").read_text())
        step("the preliminary result shows the figure and the order of analyses and choices: the one choice was written down after three analyses",
             "](figures/residual.svg)" in (x / "preliminary-result.md").read_text() and recorded["order"]["choices"]["CHOICE-001"]["after_analyses"] == 3
             and "Written down after A-003" in (x / "preliminary-result.md").read_text())
        tool("explore.py", "correct", *E, "--by", me, "--old", "seems to follow the reference", "--new", "seems to rise and fall with the reference",
             "--why", "follows was too loose a word")
        step("a slip of wording is put right without a new version of the preliminary result, and a correction that changes a number is refused",
             json.loads((x / "preliminary-result.json").read_text())["version"] == 1 and "Corrections of wording" in (x / "preliminary-result.md").read_text()
             and "never numbers" in tool("explore.py", "correct", *E, "--by", me, "--old", "over 2024", "--new", "over 2025", "--why", "x", expect=2))
        step("the exploratory study cannot end as a preliminary result before the preliminary result is reviewed, and its note cannot be resolved before it ends",
             "has not been reviewed" in tool("explore.py", "end", *E, "--by", me, "--outcome", "preliminary-result", "--summary", "x", expect=2)
             and "has not ended" in tool("explore.py", "resolve", *E, "--by", curator, "--note", "NOTE-001", "--disposition", "declined", "--comment", "x", expect=2))
        review = work / "review.md"
        review.write_text("# Review (exploring)\n\nChecked the log and both analyses. One hole: one year only.\n\n"
                          "```points\n- major: one year only, so the gain may not hold in another\n```\n")
        step("the agent that explored cannot review its own preliminary result",
             "did part of this exploratory study" in tool("explore.py", "review", *E, "--by", me, "--verdict", "no-holes-found", "--file", review, expect=2))
        step("a review under a name nobody named as a reviewer before the preliminary result existed is refused",
             "was not named as a reviewer" in tool("explore.py", "review", *E, "--by", "agent:review-fresh", "--verdict", "no-holes-found", "--file", review, expect=2))
        step("a logged analysis reproduces", "identical" in tool("explore.py", "recheck", *E, "--analysis", "A-002"))
        preliminary_result_read = lambda: hashlib.sha256((x / "preliminary-result.json").read_bytes()).hexdigest()  # noqa: E731  (the preliminary result the reviewer read)
        step("a review that does not say which preliminary result the reviewer read is refused",
             "--read-preliminary-result" in tool("explore.py", "review", *E, "--by", reviewer, "--verdict", "holes-found", "--file", review, expect=2))
        loose = work / "review-loose.md"
        loose.write_text("# Review (exploring)\n\nThe gain clearly holds, in good agreement with the wiki. One hole: one year only.\n\n"
                         "```points\n- major: one year only, so the gain may not hold in another\n```\n")
        said = tool("explore.py", "review", *E, "--by", reviewer, "--verdict", "holes-found", "--file", loose, "--read-preliminary-result", preliminary_result_read())
        step("a review that claims more than an exploratory study can show is recorded, and the overclaiming check names each phrase and its line",
             "overclaiming check (a warning, not a refusal): verdicts/REVIEW-001.md, line 3: `clearly`" in said and "`good agreement`" in said)
        tool("explore.py", "correct", *E, "--by", me, "--old", "over 2024", "--new", "over the whole of 2024", "--why", "to say the year was read whole")
        step("a correction made after the review undoes the review: the exploratory study does not end as a preliminary result until the corrected preliminary result is reviewed",
             "corrected after it was reviewed" in tool("explore.py", "end", *E, "--by", me, "--outcome", "preliminary-result", "--summary", "x", expect=2))
        tool("explore.py", "review", *E, "--by", reviewer, "--verdict", "holes-found", "--file", review, "--read-preliminary-result", preliminary_result_read())
        step("a review whose point changes the conclusion sends the preliminary result back to be revised or ended, and no decision is asked yet",
             json.loads(tool("explore.py", "status", *E, answer=True))["stage"] == "revise-or-end"
             and "change the conclusion" in tool("explore.py", "decision", *E, "--by", "human:throwaway-placeholder", "--answer", "worth-testing",
                                                 "--read-preliminary-result", preliminary_result_read(), "--local-practice", expect=2))
        tool("explore.py", "told-the-agent", *E, "--by", coordinator, "--about", "end-reviews", "--told-by", "a scientist", "--in-words",
             "One year is what we have; I will weigh that hole myself, no more review rounds.", "--read-preliminary-result", preliminary_result_read())
        step("the scientist ends the review rounds, told to the agent, and the preliminary result goes to the decision with the open point shown",
             (lambda st: st["stage"] == "decision" and "one year only" in " ".join(st["open_points_of_the_last_review"]))(
                 json.loads(tool("explore.py", "status", *E, answer=True))))

        def waiting_now() -> dict:
            return json.loads(tool("waiting.py", "--workspace", work, "--json", answer=True))

        def waiting_for(what: str, path: str) -> list:
            return [i for g in waiting_now()["groups"] if g["path"] == path for i in g["items"] if i["what"] == what]

        asked = waiting_for("decision-wanted", "explorations/EXPLORATION-A")
        step("what waits on a person (tools/waiting.py) lists the reviewed preliminary result once, for a person's decision, with the command the agent runs "
             "to record their words", len(asked) == 1 and asked[0]["who"] == "people" and f"--read-preliminary-result {preliminary_result_read()}" in asked[0]["next_step"]["command"])
        # the person's decision: is the reviewed preliminary result worth testing? An agent drafts the question; only a person answers
        step("the exploratory study cannot end as a preliminary result before a person has said the reviewed preliminary result is worth testing",
             "worth testing" in tool("explore.py", "end", *E, "--by", me, "--outcome", "preliminary-result", "--summary", "x", expect=2))
        question = work / "decision-question.yaml"
        question.write_text(yaml.safe_dump({
            "what_the_preliminary_result_shows": f"Over 2024 the second sensor rises and falls with the reference with a gain of {gain:.4f} once degraded readings are left out.",
            "why_it_might_matter": "A gain this close to one would let the second sensor stand in for the reference where the reference is down.",
            "what_would_make_it_unremarkable": "If the two sensors are calibrated against each other, a gain near one is what calibration gives and says nothing new."}))
        tool("explore.py", "ask-decision", *E, "--by", coordinator, "--file", question, "--read-preliminary-result", preliminary_result_read())
        step("an agent drafts the question a person is asked, and cannot record the answer under any name",
             "What would make it unremarkable" in (x / "decision" / "QUESTION-001.md").read_text()
             and "a person's answer" in tool("explore.py", "decision", *E, "--by", coordinator, "--answer", "worth-testing", "--read-preliminary-result", preliminary_result_read(),
                                              "--local-practice", expect=2))
        person = "human:throwaway-placeholder"  # nobody: a name for a scratch folder, typed here and nowhere that is kept
        step("typed at a command line, a person's decision is refused unless it says it is practice: it is their word to the agent",
             "--local-practice" in tool("explore.py", "decision", *E, "--by", person, "--answer", "worth-testing", "--read-preliminary-result", preliminary_result_read(), expect=2))
        said_told = tool("explore.py", "told-the-agent", *E, "--by", coordinator, "--told-by", "a scientist", "--answer", "try-something-else", "--direction",
                         "look at the low end of the record, where the degraded readings sit", "--in-words",
                         "Before anything else, look at the low end of the record, where the degraded readings sit.", "--read-preliminary-result", preliminary_result_read())
        step("the person tells the agent and the agent records their words, with the name it was given, standing `told the agent`: nothing for "
             "them to approve, and status says it plainly",
             "standing `told the agent`" in said_told and (lambda st: st["decisions_of"][-1]["standing"] == "told the agent"
                                                            and "by a scientist" in st["decision"])(json.loads(tool("explore.py", "status", *E, answer=True))))
        step("try-something-else sends the exploratory study back to exploring, with the person's direction as its next question",
             json.loads(tool("explore.py", "status", *E, answer=True))["next_question"].startswith("look at the low end"))
        step("the decision leaves the waiting list, and the direction waits there for an agent to pick it up",
             not waiting_for("decision-wanted", "explorations/EXPLORATION-A")
             and len(waiting_for("try-something-else-not-picked-up", "explorations/EXPLORATION-A")) == 1)
        tool("explore.py", "decision", *E, "--by", person, "--answer", "worth-testing", "--read-preliminary-result", preliminary_result_read(), "--local-practice")
        tool("explore.py", "end", *E, "--by", me, "--outcome", "preliminary-result", "--summary", "the gain looks close to one with degraded readings out")
        step("the agent that explored cannot make the hand-over",
             "did the exploring" in tool("explore.py", "hand-over", *E, "--by", me, "--study-id", "STUDY-A", expect=2))
        tool("explore.py", "hand-over", *E, "--by", coordinator, "--study-id", "STUDY-A", "--local-practice")
        step("the hand-over carries the person's decision and its standing",
             "**Is it worth testing?** worth testing, by human:throwaway-placeholder" in (x / "hand-over" / "request.md").read_text())
        hand = json.loads((x / "hand-over" / "hand-over.json").read_text())
        stub = yaml.safe_load((x / "hand-over" / "analysis-plan.stub.yaml").read_text())
        step("the hand-over carries the proposal of the held-out data byte for byte, and the plan stub names it",
             (x / "hand-over" / "held-out-data.yaml").read_bytes() == proposal.read_bytes()
             and stub["data"]["held_out"]["held_out_data"].endswith("hand-over/held-out-data.yaml"))
        study = studies / "STUDY-A"
        tool("sf.py", "start", "--study", study, "--id", "STUDY-A", "--question", hand["question"], "--request", x / "hand-over" / "request.md", "--by", coordinator)
        step("a study started from the hand-over keeps the exploratory study's figures, each bound by checksum, for the registration to show",
             (study / "exploration-figures" / "A-003-residual.svg").read_bytes() == (x / "figures" / "residual.svg").read_bytes()
             and json.loads((study / "study-log.jsonl").read_text().splitlines()[0])["data"]["exploration_figures"][0]["caption"].startswith("a picture"))

        def plan(window: dict) -> None:
            (study / "analysis-plan.yaml").write_text(yaml.safe_dump({
                "study": "STUDY-A", "question": hand["question"],
                "data": {"working": "the 2024 record", "held_out": {"window": window, "pair": {"record": "two-sensor", "sensor": "second"}, "path": "data/record-2025.json",
                                                                 "held_out_data": stub["data"]["held_out"]["held_out_data"]}},
                "tests": {"held-out": {"fetch": ["{python}", "fetch.py"], "command": ["{python}", "confront.py"], "output_record": "output-records/held-out.json"}}}))

        plan({"start": "2025-01-01", "end": "2025-12-31"})
        step("a study started from the hand-over that holds out the held-out year keeps to what the exploratory study held out",
             "PASS" in tool("explore.py", "check-study", *E, "--study", study))
        plan({"start": "2024-01-01", "end": "2024-12-31"})
        step("a study that holds out the explored year is refused",
             "cannot be used to confirm" in tool("explore.py", "check-study", *E, "--study", study, expect=2))
        plan({"start": "2025-01-01", "end": "2025-12-31"})
        step("no role's commands include the registration or the sign-off, and the tool has no command that signs",
             "invalid choice" in tool("explore.py", "sign-off", *E, expect=2))

        # an analysis that proved useful becomes a method of the factory: here in a scratch copy of the factory, because the
        # repository keeps no runs. The promotion is a change to the factory, recorded with a prediction and validated.
        repo_copy = work / "factory-copy"
        for part in ("factory", "tools"):
            shutil.copytree(ROOT / part, repo_copy / part, ignore=shutil.ignore_patterns("__pycache__"))
        (repo_copy / "examples" / "stand-alone").mkdir(parents=True)
        shutil.copytree(HERE / "system-trial", repo_copy / "examples" / "stand-alone" / "system-trial")
        readme = work / "method-readme.md"
        readme.write_text("# gain-with-intercept\n\n**What it computes.** The gain of the second sensor on the reference by least squares with an "
                          "intercept, the intercept and the residual spread, with an optional screen on the flag.\n\n**On what inputs.** One JSON record "
                          "with `rows`, each holding `reference`, `sensor`, `flag` and `time`.\n\n**Known limits.** No uncertainty on the gain, "
                          "no handling of a step in the offset, and readings are taken as independent.\n")
        tool("explore.py", "promote", *E, "--by", me, "--analysis", "A-002", "--name", "gain-with-intercept", "--readme", readme, "--methods", repo_copy / "methods")
        method = repo_copy / "methods" / "gain-with-intercept"
        kat = ran(["uv", "run", str(method / "simulation_study.py")])
        step("an analysis's script is promoted to a method, with the exploratory study's runs of it as simulation cases, and its tests reproduce them",
             sorted(json.loads((method / "method.json").read_text())["cases"]) == ["A-001", "A-002"] and "PASS (2 of 2)" in kat)
        step("the promotion is a change to the factory: the validator refuses it until the change log records it with a prediction",
             "no record of the change log names" in tool("check_factory.py", repo_copy / "factory", expect=1))
        change = work / "studies" / "CHANGE-PROMOTE"
        tool("sf.py", "start", "--study", change, "--id", "CHANGE-PROMOTE", "--by", coordinator, "--question", "Does the promoted gain method reproduce its analyses?")
        tool("sf.py", "log-change", "--study", change, "--by", coordinator, "--log", repo_copy / "factory" / "change-log.jsonl",
             "--factory", repo_copy / "factory", "--problem", "an analysis that proved useful is rewritten by hand in every study",
             "--change", "Promote methods/gain-with-intercept from EXPLORATION-A, A-002", "--rationale", "tools grow as they are used",
             "--predicted", "its two simulation cases reproduce, and a study that uses it runs them first")
        step("recorded with a prediction, the promoted method is valid", "check-factory: VALID" in tool("check_factory.py", repo_copy / "factory"))

        # after work: a draft for the queue, checked, and found again as a draft
        tool("explore.py", "curation-list", *E)
        (queue / "pages").mkdir(parents=True)
        draft = queue / "pages" / "one-degraded-reading-steers-the-gain.md"
        head = {"type": "pitfall", "title": "One degraded reading at the low end steers the gain of the two-sensor record",
                "description": "Seen while exploring the 2024 record.", "tags": ["flagged", "readings", "sensor", "gain", "degraded"],
                "generated": {"by": "stand-alone-run/no-model", "at": "2026-11-26T00:00:00Z"}, "status": "draft", "seen_while": "exploring",
                "drafted_from": {"exploration": "EXPLORATION-A", "notes": ["NOTE-001"], "by": curator},
                "sources": [{"id": "analysis", "resource": "explorations/EXPLORATION-A/output-records/A-002.json", "title": "the analysis with the screen"}]}
        said = tool("explore.py", "contribution", *E)
        step("the contribution statement of the preliminary result says who did each kind of work, the agents with the model they declared, and what the log cannot show",
             "| deciding whether it is worth testing | human:throwaway-placeholder (a person, by the name typed) | 1 |" in said and "| exploring | agent:analyst-a (an AI agent, the analyst role" in said
             and "| deciding whether it is worth testing | a scientist (a person, by the name given to the agent, which recorded their words; standing: told the agent" in said
             and "What the logs cannot show" in said)
        who = json.loads((x / "contribution.json").read_text())["paragraph"]
        body = (f"\n# One degraded reading steers the gain\n\nSeen while exploring one year. With every reading the gain is {gain_all}; with degraded readings out it is {gain}.[^analysis]\n\n"
                f"**Who did what.** {who} The log cannot show thinking that left no event, and a model is declared, not proven.\n\n[^analysis]: the analysis\n")
        draft.write_text("---\n" + yaml.safe_dump(head, sort_keys=False) + "---\n" + body)
        step("a draft that bears on a wiki page without saying how is refused",
             "does not say how it relates" in tool("knowledge.py", "check-drafts", "--queue", queue, "--wiki", wiki, expect=2))
        head["relates_to"] = [{"concept": "flagged-readings.md", "relation": "extends", "why": "adds what one degraded reading did to the gain in 2024"}]
        draft.write_text("---\n" + yaml.safe_dump(head, sort_keys=False) + "---\n" + body)
        step("the draft passes the rules of the queue", "PASS" in tool("knowledge.py", "check-drafts", "--queue", queue, "--wiki", wiki))
        signed = dict(head, verified={"by": "human:someone", "at": "2026-11-26T00:00:00Z"})
        draft.write_text("---\n" + yaml.safe_dump(signed, sort_keys=False) + "---\n" + body)
        step("a draft marked as signed is refused", "carries a sign-off" in tool("knowledge.py", "check-drafts", "--queue", queue, "--wiki", wiki, expect=2))
        draft.write_text("---\n" + yaml.safe_dump(head, sort_keys=False) + "---\n" + body)
        tool("knowledge.py", "check-drafts", "--queue", queue, "--wiki", wiki)
        tool("explore.py", "resolve", *E, "--by", curator, "--note", "NOTE-001", "--disposition", "drafted", "--ref", "knowledge-queue/pages/" + draft.name)
        out = tool("knowledge.py", "about", "--question", "Does a degraded reading steer the gain of the two-sensor record?", "--wiki", wiki, "--drafts", queue)
        step("a second question finds the drafted page, marked as a draft and not signed", draft.name in out and "DRAFT IN THE QUEUE, NOT SIGNED" in out)
        status = json.loads(tool("explore.py", "status", *E, answer=True))
        step("the exploratory study is ended, handed over, and everything it wrote checks out",
             status["stage"] == "ended" and status["handed_over_to"] == "STUDY-A" and "PASS" in tool("explore.py", "check-log", *E))
        step("the study started from it stands at the plan stage, waiting for a real plan, with nothing registered or signed",
             json.loads(tool("sf.py", "status", "--study", study, answer=True))["stage"] in ("plan", "test")
             and not any(json.loads(ln)["kind"] in ("registration.recorded", "sign-off.recorded") for ln in (study / "study-log.jsonl").read_text().splitlines()))

        # the confirmatory loop, as far as a tool can take it: a study through its tests, stopping before the registration
        trial = studies / "STUDY-B"
        trial.mkdir()
        template = HERE / "system-trial"
        trial_plan = yaml.safe_load((template / "analysis-plan.yaml").read_text())
        trial_plan["study"] = "STUDY-B"
        trial_plan["roots"] = {k: str((template / v).resolve()) for k, v in trial_plan["roots"].items()}  # the copy stands elsewhere
        # a figure for the people at the registration to look at: the dry run case drawn by the skill's own plotting script
        trial_plan["dry_runs"][0]["steps"].append(["{python}", plot, "{study}/dry-run/dry_run_case.json", "--rows", "satellite.rows", "--x", "time",
                                                     "--y", "wse_m", "--color", "reach_q", "--out", "{study}/figures/dry-run-case.svg"])
        trial_plan["dry_runs"][0]["figures"] = [{"file": "figures/dry-run-case.svg",
                                                   "shows": "the dry run case's satellite elevations through its year, coloured by quality flag"}]
        (trial / "analysis-plan.yaml").write_text(yaml.safe_dump(trial_plan, sort_keys=False))
        S = ("--study", trial)
        tool("sf.py", "start", *S, "--id", "STUDY-B", "--question", trial_plan["question"], "--by", coordinator)
        fit.write_text(yaml.safe_dump({"answer_is": "exact", "data_at_hand": "yes", "mostly": "computation",
                                       "person_must_supply": "nothing but the registration and the reading of the sealed answer",
                                       "verdict": "good-fit", "why": "a system trial on a synthetic case: the answer is a number the sealed truth settles",
                                       "taste_needed": "a person who looks at the dry run's figure before the registration",
                                       "model_may_already_know": "the blind case is made at its unblinding, so no model can know it from training"}))
        tool("sf.py", "fit", *S, "--by", coordinator, "--file", fit)
        # the library (factory version 0.53.0, docs/LIBRARY.md): the work the plan stands on enters the study's library through the
        # tool, and the plan's `published` names its entry. Here it is an unpublished note of the scientist's (no DOI to ask); its full
        # text stays in your library, which is a folder in the scratch folder, never yours.
        notes = work / "my-notes" / "second-sensor-notes.md"
        notes.parent.mkdir()
        notes.write_text("# Notes on the second sensor\n\n## 2 The screen\n\nReadings the sensor flags as degraded are left out before the "
                         "gain is fitted, because one degraded reading at the low end can steer it.\n")
        said = tool("sf.py", "library", "add", notes, "--study", trial, "--by", person, "--role", "method", "--title", "Notes on the second sensor",
                    "--authors", "Scientist, A.", "--year", "2026", "--unpublished", "--passage-at", "section 2",
                    "--passage", "Readings the sensor flags as degraded are left out before the gain is fitted")
        entry = yaml.safe_load((trial / "library.yaml").read_text())["entries"][0]
        step("`sf.py library add` puts a work into the study's library with its origin, a located passage with its checksum and the role "
             "proposed; the full text stays in your library, on this machine, and the study holds no copy",
             "added to the study's library" in said and entry["origin"]["kind"] == "added" and entry["role"]["is"] == "method"
             and entry["passages"][0]["at"] == "section 2" and len(entry["passages"][0]["sha256"]) == 64
             and entry["retraction"]["status"] == "not checked" and (work / "your-settings" / "library" / entry["full_text"]["file"]).is_file()
             and not any("can steer it" in f.read_text(errors="replace") for f in trial.rglob("*") if f.is_file()))
        cited = dict(trial_plan, published=[{"library": "nobody2020", "says": "a degraded reading steers the gain"}])
        (trial / "analysis-plan.yaml").write_text(yaml.safe_dump(cited, sort_keys=False))
        step("a plan whose `published` names no entry of the study's library is refused by the plan check",
             "names no entry of the study's library" in tool("sf.py", "check-plan", *S, expect=2))
        cited["published"] = [{"library": entry["id"], "says": "a degraded reading at the low end steers the gain, so degraded readings are screened"}]
        (trial / "analysis-plan.yaml").write_text(yaml.safe_dump(cited, sort_keys=False))
        said = tool("sf.py", "library", "role", entry["id"], "method", "--study", trial, "--by", me, "--told-by", "the scientist",
                    "--in-words", "yes, the screen in my notes is the method")
        listed = tool("sf.py", "library", "list", "--study", trial, answer=True)
        step("the scientist's confirmation of the role is recorded in their words with the standing told the agent, and `library list` "
             "reads both libraries", "standing: told the agent" in said and "Your library" in listed and "The study's library" in listed
             and "confirmed (standing: told the agent" in listed)
        kept_library = (trial / "library.yaml").read_text()
        (trial / "library.yaml").write_text(kept_library.replace("section 2", "section 3"))
        step("a study's library edited by hand is refused", "edited by hand" in tool("sf.py", "check-plan", *S, expect=2))
        step("each change to the study's library is in the study log", sum(1 for ln in (trial / "study-log.jsonl").read_text().splitlines()
                                                                           if json.loads(ln)["kind"] == "library.written") == 2)
        (trial / "library.yaml").write_text(kept_library)
        step("a second study, a system trial on a synthetic record, is started and its plan is complete",
             "the analysis plan is complete" in tool("sf.py", "check-plan", *S))
        step("its unblinding is refused before the registration",
             "REFUSED" in tool("sf.py", "unblind", *S, "--by", coordinator, expect=2))
        step("the simulation study pass: the method meets every criterion the plan sets, on synthetic records with the truth put in",
             "pass" in tool("sf.py", "test", "simulation-study", *S, "--by", me) and (trial / "output-records" / "simulation-study.json").is_file())
        tool("sf.py", "test", "working-data", *S, "--by", me)
        tool("sf.py", "dry-run", *S, "--id", "unblinding-path", "--by", me)
        trial_status = json.loads(tool("sf.py", "status", *S, answer=True))
        step("status says which factory this is (the factory's checksum and version) and shows the models: declared by the factory, and recorded in the log",
             len(trial_status["definition"]["sha256"]) == 64 and trial_status["definition"]["this_factorys_own"]
             and set(trial_status["models"]["declared_by_the_definition"]) == {"analyst", "coordinating", "curating", "review", "writer"}
             and trial_status["models"]["recorded_in_the_log"] == {coordinator: [MODEL], me: [MODEL]}
             and len(trial_status["models"]["remarks"]) == 2)
        step("with its tests and its dry run passed the study stands at the registration, which is a person's act: no tool and no agent takes it further",
             trial_status["stage"] == "register" and "PASS" not in tool("sf.py", "record-registration", *S, "--by", me, "--evidence", "https://example.invalid/not-a-person", expect=2)
             and not any(json.loads(ln)["kind"] in ("registration.recorded", "unblinding.started", "sign-off.recorded") for ln in (trial / "study-log.jsonl").read_text().splitlines()))

        # The registration itself. In a real study it is a pull request: an agent writes the request, and people approve and
        # merge it on the protected branch of the repository where the study lives (factory/harnesses/github). This
        # example runs in a scratch folder that is no repository and has no branch to merge into, and this repository
        # keeps no runs, so it shows the request and then uses practice mode, which says of itself that it is practice.
        tool("sf.py", "request-registration", *S, "--by", coordinator, "--recommend", "merge", "--why",
             "The tests and the dry run passed on this plan and code, and the rule refutes a false gain in the simulation study.",
             "--asked", "What difference in the gain would matter to you?=Ten percent either side of one.",
             "--asked", "Which data could you supply that we have not seen?=None: the blind case is made at the unblinding.")
        asked = (trial / "registration-request" / "EVIDENCE.md").read_text()
        top = sf_common.summary_part(asked)
        step("the registration request begins with the summary (what you are deciding, the agent's recommendation labelled as its view, what "
             "each answer leads to, what being wrong would cost), readable at a glance, then what the person told the agent and the five-minute version",
             top and not sf_common.top_problems(asked) and "(the agent's view, not the decision)" in top
             and asked.index("## What you are deciding") < asked.index("## What you told the agent") < asked.index("## The five-minute version")
             < asked.index("## The full record") < asked.index("# The details")
             and "*What difference in the gain would matter to you?* Ten percent either side of one." in asked)
        step("the registration request shows what is published from the study's library, with its role",
             "Scientist (2026), Notes on the second sensor" in asked and "(role: method, confirmed; retraction not checked" in asked)
        (work / "registration-summary.md").write_text(top + "\n")
        step("the registration request shows the fit note from intake", "**Good fit for agents**, noted by agent:coordinating-a" in asked)
        step("the registration request shows the dry run's figure as a picture with its caption, asks the person to look at it, and binds it",
             "## The figures: look at each one yourself" in asked and "](../figures/dry-run-case.svg)" in asked and "Look at each figure yourself" in asked
             and "figures/dry-run-case.svg" in json.loads((trial / "registration-request" / "manifest.json").read_text())["figures"])
        step("an agent can write the registration request: an evidence summary in plain words and a manifest of checksums, with nothing registered",
             "## The question" in asked and "## The held-out data that will check the idea, and why it was chosen" in asked
             and "a blind test case that the tool makes and seals at the unblinding" in asked
             and json.loads((trial / "registration-request" / "manifest.json").read_text())["definition"]["sha256"] == trial_status["definition"]["sha256"]
             and "requested" in str(json.loads(tool("sf.py", "status", *S, answer=True))["acts"]["registration"])
             and not any(json.loads(ln)["kind"] == "registration.recorded" for ln in (trial / "study-log.jsonl").read_text().splitlines()))
        waits = waiting_now()
        step("the registration request waits on people, and the drafted page waits on the responsible scientist, each once, oldest first, in plain words too",
             len(waiting_for("registration-request-not-merged", "studies/STUDY-B")) == 1
             and len(waiting_for("draft-awaiting-the-responsible-scientist", "explorations/EXPLORATION-A")) == 1
             and "registration-request/EVIDENCE.md" in tool("waiting.py", "--workspace", work, answer=True)
             and [g["path"] for g in waits["groups"]][0] == "explorations/EXPLORATION-A")
        (work / "waiting.md").write_text(tool("waiting.py", "--workspace", work, answer=True))
        step("a registration typed at a command line, under a person's name and with a link, is refused unless it says it is practice",
             "the registration is a pull request" in tool("sf.py", "record-registration", *S, "--by", person, "--evidence", "https://example.invalid/not-a-review", expect=2))
        tool("sf.py", "record-registration", *S, "--by", person, "--evidence", "https://example.invalid/not-a-review", "--local-practice")
        step("once the registration is recorded the request leaves the waiting list", not waiting_for("registration-request-not-merged", "studies/STUDY-B"))
        credit = tool("sf.py", "contribution", *S)
        step("the study's contribution statement credits the practice registration to the name typed, the tests to the analyst with its declared model, "
             "and lists the steps with no event yet",
             "| registering the plan | human:throwaway-placeholder (a person, by the name typed) | 1 |" in credit
             and f"| planning the method and its simulation study | agent:analyst-a (an AI agent, the analyst role, model {MODEL} as declared) | 3 |" in credit
             and "Steps with no event yet:" in credit and "signing off" in credit.split("Steps with no event yet:")[1].split("\n")[0])
        # settings in layers (factory version 0.52.0): your own layer, and the science settings frozen at the registration
        (work / "your-settings").mkdir(exist_ok=True)
        (work / "your-settings" / "settings.yaml").write_text("outputs:\n  paper_draft:\n    venue: agu\n")
        why = tool("sf.py", "settings", "--why", "outputs.paper_draft.venue", answer=True)
        frozen = next(json.loads(ln) for ln in (trial / "study-log.jsonl").read_text().splitlines()
                      if json.loads(ln)["kind"] == "registration.recorded")["data"]["settings"]
        step("your settings: `sf.py settings --why` names the layer that set a value (yours, here), and the registration froze every setting "
             "that touches the science with its layer, and nothing that touches only the writing",
             why.startswith("outputs.paper_draft.venue = agu") and "set by: you" in why
             and frozen["values"].get("criteria.power_to_refute_when_false") == 0.8 and frozen["layers"]["criteria.power_to_refute_when_false"] == "default"
             and not any(k.startswith("outputs.") for k in frozen["values"])
             and "frozen at the registration (set then by default)" in tool("sf.py", "settings", "--study", trial, "--why", "criteria.coverage_when_true", answer=True))
        (work / "your-settings" / "settings.yaml").unlink()
        practice = json.loads(tool("sf.py", "status", *S, answer=True))
        step("a practice registration says so in the study's status, and the held-out data is not unblinded unless the caller says practice too",
             practice["acts"]["practice"] is True and "cannot close as a signed finding" in practice["acts"]["registration"]["note"]
             and "practice registration" in tool("sf.py", "unblind", *S, "--by", coordinator, expect=2)
             and not any(json.loads(ln)["kind"] == "unblinding.started" for ln in (trial / "study-log.jsonl").read_text().splitlines()))
        # The five standings of an act. This example can show the first only: `told the agent` is a steer's, `approved on
        # GitHub, not checked` needs a merge in a repository, `approved and checked` needs the platform to be asked, and `approved on this machine`
        # a factory in local mode, and a scratch folder in practice mode has none of them.
        checked = json.loads(tool("sf.py", "verify-acts", *S, "--by", coordinator, answer=True))
        step("the status names the five standings an act can have and gives this registration the first, practice; asked to verify it, the tool "
             "says a typed registration has nothing to verify and stays practice",
             practice["acts"]["standings"].startswith("each act has one of five standings: practice; told the agent; approved on GitHub, "
                                                      "not checked; approved and checked; approved on this machine.")
             and practice["acts"]["registration"]["standing"] == "practice" and checked["acts"]["registration"]["standing"] == "practice"
             and "nothing to verify" in checked["acts"]["registration"]["said"] and checked["acts"]["sign-off"]["standing"] is None)
        standings_shown = f"{practice['acts']['standings'].split('.')[0]}. The registration of STUDY-B: {practice['acts']['registration']['standing']}."

        # A third study: an estimate registered in advance. The plan fixes, before its held-out data is unblinded, what will be
        # estimated (the gain of a blind case), how (the registered method) and how it is reported (the estimate and its 95 percent
        # interval), and the unblinding gives no verdict. It is what a study turns into when its rule cannot decide.
        est = studies / "STUDY-C"
        est.mkdir()
        est_plan = {k: v for k, v in trial_plan.items() if k != "rules"}
        est_plan.update(study="STUDY-C", study_kind="estimate",
                        question="In a blind test case, how large is the gain that was put in, and how wide is its 95 percent interval?",
                        independence="The blind case is made at the unblinding from operating-system entropy; the method never sees what was put in.",
                        overturn="An estimate overturns nothing: a later estimate on more data, or an interval that excludes this one, revises it.",
                        estimates=[{"id": "gain", "role": "primary", "statement": "The gain of the blind case, with its 95 percent interval.",
                                    "estimate": "gain.gain", "interval": {"low": "gain.ci_low", "high": "gain.ci_high", "level": 0.95},
                                    "coverage_evidence": {"path": "estimates.gain",
                                                          "require": [{"field": "coverage_when_true", "op": ">=", "value": 0.90}]}}])
        est_plan["headline"] = {"units": "times the reference"}
        est_plan["model_may_already_know"] = "The blind case is made at its unblinding, so no model can know it from training."  # the estimate and its interval in these units come first in the requests and the finding
        known_cmd = est_plan["tests"]["simulation-study"]["command"]
        known_cmd[known_cmd.index("--cases") + 1] = "800"  # fewer cases than the trial's, to keep the example short; 400 let a hard case dip below its coverage now and then
        (est / "analysis-plan.yaml").write_text(yaml.safe_dump(est_plan, sort_keys=False))
        C = ("--study", est)
        tool("sf.py", "start", *C, "--id", "STUDY-C", "--question", est_plan["question"], "--by", coordinator)
        step("a plan of kind `estimate` passes the plan check: it names the estimate, its interval and level, and the interval's coverage criterion",
             "the analysis plan is complete" in tool("sf.py", "check-plan", *C))
        tool("sf.py", "test", "simulation-study", *C, "--by", me)
        log_c = [json.loads(ln) for ln in (est / "study-log.jsonl").read_text().splitlines()]
        known_c = json.loads((est / "output-records" / "simulation-study.json").read_text())
        step("the first run of the simulation study fixes the criteria and draws a seed before it runs, and the output record records the seed",
             [e["kind"] for e in log_c][1:4] == ["criteria.fixed", "seed.drawn", "test.run"]
             and known_c["seed"] == next(e for e in log_c if e["kind"] == "seed.drawn")["data"]["seed"]
             and known_c["estimates"]["gain"]["coverage_when_true"] >= 0.90)
        tool("sf.py", "test", "working-data", *C, "--by", me)
        tool("sf.py", "dry-run", *C, "--id", "unblinding-path", "--by", me)
        tool("sf.py", "request-registration", *C, "--by", coordinator, "--recommend", "merge", "--why", "The interval covered the gain put in, on known cases.")
        asked_c = (est / "registration-request" / "EVIDENCE.md").read_text()
        step("the registration request says in its summary that this is an estimate registered in advance, with no verdict, and shows the seed",
             "estimate registered in advance" in sf_common.summary_part(asked_c) and "no verdict" in sf_common.summary_part(asked_c)
             and not sf_common.top_problems(asked_c) and "the simulation study ran with seed" in asked_c)
        tool("sf.py", "record-registration", *C, "--by", person, "--evidence", "https://example.invalid/not-a-review", "--local-practice")
        opened = tool("sf.py", "unblind", *C, "--by", coordinator, "--local-practice")
        done_c = [json.loads(ln) for ln in (est / "study-log.jsonl").read_text().splitlines() if json.loads(ln)["kind"] == "unblinding.finished"][-1]["data"]
        step("the unblinding reports the estimate and its 95 percent interval, and no verdict",
             done_c["outcomes"] == {"gain": "estimated"} and set(done_c["estimates"]["gain"]) == {"estimate", "low", "high", "level"}
             and "The estimate registered in advance: gain" in opened)
        draft = work / "estimate-finding.md"
        draft.write_text("The gain of the blind case is reported below with its interval.\n")
        first_line = tool("sf.py", "attach", *C, "--by", me, "--file", draft, expect=2).split("word for word, and attach again: ")[1].strip().splitlines()[0]
        draft.write_text(first_line + "\n\nThe gain of the blind case is reported below with its interval.\n")
        said = tool("sf.py", "attach", *C, "--by", me, "--file", draft, expect=2)
        sentence = said.split("word for word, and attach again: ")[1].strip().splitlines()[0]
        step("a finding of an estimate that does not say it is an estimate registered in advance is refused, with the sentence to use",
             "estimate registered in advance" in sentence)
        draft.write_text(first_line + "\n\n" + sentence + "\n\nThe gain is supported by the blind case.\n")
        step("a finding of an estimate that carries a verdict is refused, naming the word",
             "`supported`" in tool("sf.py", "attach", *C, "--by", me, "--file", draft, expect=2))
        draft.write_text(first_line + "\n\n" + sentence + "\n\nThe gain of the blind case is reported below with its interval.\n")
        said = tool("sf.py", "attach", *C, "--by", me, "--file", draft, expect=2)
        lead_with = said.split("for example: ")[1].split(" Nothing was attached")[0].strip()
        step("a finding whose first sentence does not lead with the estimate and its interval in the plan's units is refused, with one to use",
             "leads with the estimate and its interval" in said and "times the reference (95 percent interval" in lead_with)
        draft.write_text(first_line + "\n\n" + lead_with + "\n\n" + sentence + "\n\nThe gain of the blind case is reported below with its interval.\n")
        tool("sf.py", "attach", *C, "--by", me, "--file", draft)
        attached_c = next((est / "finding").iterdir()).read_text()
        step("the finding as attached carries the estimate and its interval from the output record, and the criteria beside the factory's usual values",
             "## The estimate registered in advance, from the output record" in attached_c and "95 percent interval" in attached_c
             and "interval coverage at least 0.90 (the factory's usual value: at least 0.90)" in attached_c)
        # The result page (factory version 0.49.0): one phone screen, the numbers and the standing the tool's, the plain words the
        # analyst's, written right after the finding.
        words_c = work / "result-words.yaml"
        words_c.write_text(yaml.safe_dump({"means": "The method recovers the gain of a case it never saw, within a narrow interval, so its "
                                                    "estimate can be used on a record like this one.",
                                           "caveats": ["One synthetic case only: a real record with gaps, drift or a changed sensor could move "
                                                       "the estimate outside this interval."]}, sort_keys=False))
        tool("sf.py", "result", *C, "--by", me, "--file", words_c)
        page_c = (est / "RESULT.md").read_text()
        page_words_c = len(re.sub(r"[#*`|]|(?<!\w)-|-(?!\w)", " ", re.sub(r"\]\([^)]*\)", "]", page_c)).split())
        step(f"the study's result page is one phone screen ({page_words_c} words, at most 250): the estimate and its interval first, with no "
             "verdict, then how it stands and the caveat that would change the conclusion",
             page_words_c <= 250 and page_c.splitlines()[2].startswith("**The estimate.** ") and "with no verdict" in page_c.splitlines()[2]
             and "**How it stands.** Not signed off yet." in page_c and "**What could change the conclusion.**" in page_c)

        # The factory updated: a throwaway pair of git repositories, the science factory and a study repository copied from
        # it, as docs/FIRST-STUDY.md sets one up. Upstream then changes an agent's file; the update keeps the study
        # repository's own edits, moves the pin, and writes the pull request's description.
        pair = work / "update-pair"
        upstream, mine = pair / "science-factory", pair / "my-science"

        def git_in(repo: Path, *words) -> str:
            return ran(["git", "-C", str(repo), "-c", "user.name=stand-alone", "-c", "user.email=stand-alone@example.invalid",
                        "-c", "commit.gpgsign=false", *words], answer=True)
        for repo in (upstream, mine):
            for part in ("factory", "tools", "methods"):
                shutil.copytree(ROOT / part, repo / part, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(HERE / "system-trial", repo / "examples" / "stand-alone" / "system-trial")
            git_in(repo, "init", "-q", "-b", "main")
        git_in(upstream, "add", "-A")
        git_in(upstream, "commit", "-q", "-m", "the science factory")
        version = yaml.safe_load((ROOT / "factory" / "factory.yaml").read_text())["version"]
        fy = mine / "factory" / "factory.yaml"
        fy.write_text(fy.read_text().replace("example-org/example-studies", "owner/my-science").replace(f"version: {version} ", f"version: {version}+local.1 ", 1))
        here_tools = mine / "tools"
        ran(["uv", "run", str(here_tools / "sf.py"), "log-change", "--study", str(mine / "studies" / "SETUP"), "--by", person,
             "--log", str(mine / "factory" / "change-log.jsonl"), "--factory", str(mine / "factory"), "--problem", "the factory names the example repository",
             "--change", f"repository: the platform the acts share names owner/my-science, as version {version}+local.1",
             "--rationale", "the acts are verified on the repository where the studies live", "--predicted", "check_factory.py says VALID"])
        ran(["uv", "run", str(here_tools / "factory_update.py"), "pin", "--repo", str(mine), "--source", str(upstream)])
        git_in(mine, "add", "-A")
        git_in(mine, "commit", "-q", "-m", "the factory, copied, named and pinned")
        review_file = upstream / "factory" / "agents" / "review" / "agent.md"
        review_file.write_text(review_file.read_text() + "\nRead the request before the plan.\n")
        ufy = upstream / "factory" / "factory.yaml"
        ufy.write_text(ufy.read_text().replace(f"version: {version} ", "version: 99.0.0 ", 1))
        ran(["uv", "run", str(upstream / "tools" / "sf.py"), "log-change", "--study", str(pair / "CHANGE-99"), "--by", coordinator, "--model", MODEL,
             "--log", str(upstream / "factory" / "change-log.jsonl"), "--factory", str(upstream / "factory"),
             "--problem", "the review agent reads the plan before the request", "--change", "Factory version 99.0.0: the review agent reads the request first.",
             "--rationale", "a review starts from what was asked", "--predicted", "check_factory.py says VALID"])
        git_in(upstream, "add", "-A")
        git_in(upstream, "commit", "-q", "-m", "upstream 99.0.0")
        status = json.loads(ran(["uv", "run", str(here_tools / "factory_update.py"), "status", "--repo", str(mine), "--source", str(upstream), "--json"], answer=True))
        step("the study repository's pin sees that the science factory has moved, and that the update keeps the repository's own name",
             status["moved"] and status["update_needed"] and not status["refused"]
             and {"field": "procedure.platform.repository", "value": '"owner/my-science"'} in status["factory"]["fields_kept_here"])
        body = pair / "PULL_REQUEST.md"
        ran(["uv", "run", str(here_tools / "factory_update.py"), "update", "--repo", str(mine), "--source", str(upstream), "--by", person,
             "--body-out", str(body), "--git-identity", "stand-alone <stand-alone@example.invalid>"])
        merged = yaml.safe_load(fy.read_text())
        step("the update is written on a branch: upstream's change in, the repository's name kept, a local version, the pin moved, and a "
             "pull request description with the summary of the change and the change-log record between the two versions",
             git_in(mine, "rev-parse", "--abbrev-ref", "HEAD").strip() == "factory-update/99.0.0"
             and "Read the request before the plan." in (mine / "factory" / "agents" / "review" / "agent.md").read_text()
             and merged["procedure"]["platform"]["repository"] == "owner/my-science" and merged["version"] == "99.0.0+local.1"
             and yaml.safe_load((mine / "factory-pin.yaml").read_text())["version"] == "99.0.0"
             and "Factory version 99.0.0: the review agent reads the request first." in body.read_text() and "**valid**" in body.read_text()
             and "check-factory: VALID" in ran(["uv", "run", str(here_tools / "check_factory.py")], answer=True))

        # Data described as STAC, and a Parquet analysis inside the sandbox: a synthetic gauge
        # record in two Parquet files, 2024 to explore and 2025 kept unopened, in a folder the exploratory study is not given
        gauge, held = work / "gauge-data", work / "gauge-held"
        gauge.mkdir()
        held.mkdir()
        ran(["uv", "run", str(HERE / "make_parquet.py"), "2024", str(gauge / "2024.parquet")])
        ran(["uv", "run", str(HERE / "make_parquet.py"), "2025", str(held / "2025.parquet")])
        said = tool("held_out.py", "describe", "--files", gauge / "2024.parquet", held / "2025.parquet", "--date-column", "day",
                    "--lat-column", "lat", "--lon-column", "lon", "--subject", "record=gauge", "--what", "a synthetic river gauge, one file a year",
                    "--stac", work / "gauge-stac")
        item = json.loads((work / "gauge-stac" / "items" / "2025.json").read_text())
        step("the data is described as STAC from its date and position columns only: a Collection, one Item for each file with its start "
             "and end, its place, and its file by checksum and size",
             "STAC description written" in said and item["geometry"]["type"] == "Point"
             and item["properties"]["start_datetime"] == "2025-01-01T00:00:00Z"
             and item["assets"]["data"]["file:checksum"] == "1220" + hashlib.sha256((held / "2025.parquet").read_bytes()).hexdigest()
             and "stage" not in (work / "gauge-stac" / "items" / "2025.json").read_text())
        xg = work / "explorations" / "EXPLORATION-G"
        said = tool("held_out.py", "propose", "--metadata", work / "gauge-stac" / "collection.json", "--kind", "later-period", "--from", "2025-01-01",
                    "--what", "the whole of 2025 at the gauge", "--why", "only 2024 has been looked at", "--unfair", "a new gauge datum in 2025",
                    "--by", me, "--studies", studies, "--out", xg / "held-out-data.yaml")
        step("the held-out data is proposed as a STAC query, its Item bound by ID and checksum",
             "As a STAC query" in said and "2025 (" in said)
        tool("explore.py", "start", "--exploration", xg, "--id", "EXPLORATION-G", "--by", me, "--question", "How fast does the gauge rise?",
             "--request", request, "--working", "2024 at the gauge", "--working-data", gauge,
             "--held-out-data", xg / "held-out-data.yaml")
        tool("explore.py", "known", "--exploration", xg, "--by", me, "--wiki", wiki)
        shutil.copyfile(HERE / "analyses" / "duck_slope.py", xg / "analyses" / "duck_slope.py")
        said = tool("explore.py", "run", "--exploration", xg, "--by", me, "--why", "the slope of the stage on the day",
                    "--", "uv", "run", "analyses/duck_slope.py", gauge / "2024.parquet")
        output_record = json.loads((xg / "output-records" / "A-001.json").read_text())
        step("an analysis uses DuckDB over Parquet working data inside the sandbox: the sandbox read every row's date first, and DuckDB in the "
             "analysis could not read a remote file", "slope of the stage per day: 0.0100" in said and "a remote file: refused" in said
             and output_record["ran_in"]["parquet_read_by_the_sandbox"] and list(output_record["ran_in"]["parquet_read_by_the_sandbox"].values())[0]["rows"] == 365)
        shutil.copyfile(held / "2025.parquet", xg / "analyses" / "copy.parquet")
        step("a copy of the held-out Item's file is refused, by its checksum and by its dates",
             "the file of the held-out Item 2025" in tool("explore.py", "run", "--exploration", xg, "--by", me, "--why", "2025",
                                                           "--", "uv", "run", "analyses/duck_slope.py", "analyses/copy.parquet", expect=2))
        (xg / "analyses" / "copy.parquet").unlink()
        # A marimo notebook as an analysis. (Its page is not exported here:
        # marimo runs an export's cells in a child process, where DuckDB cannot start inside the kernel sandbox. The self-test
        # of tools/explore.py exports the page of a notebook that does not use DuckDB.)
        shutil.copyfile(HERE / "analyses" / "gauge_nb.py", xg / "analyses" / "gauge_nb.py")
        said = tool("explore.py", "run", "--exploration", xg, "--by", me, "--why", "the slope of the stage on the day, in a notebook",
                    "--", "uv", "run", "analyses/gauge_nb.py", gauge / "2024.parquet")
        output_record = json.loads((xg / "output-records" / "A-002.json").read_text())
        step("a marimo notebook is an analysis: it runs in the sandbox top to bottom as a script, with DuckDB over the Parquet working data, and "
             "prints the slope", "slope of the stage per day: 0.0100" in said and output_record["ran_in"]["notebook"]["kind"] == "marimo")

        # What the workspace did, counted: a report in Markdown and as one page of HTML
        tool("report.py", "--workspace", work, "--out", work / "report.md", "--html", work / "report.html")
        said = (work / "report.md").read_text()
        counted = json.loads(tool("report.py", "--workspace", work, "--json", answer=True))
        step("the report counts the studies and the exploratory study by stage and outcome, the time at each stage and waiting on a person, "
             "the models recorded, says no cost was recorded, and first says why it scores nothing",
             said.splitlines()[2] == counted["why_no_score"] and "## Time at each stage" in said and "## Waiting on a person" in said
             and "none was recorded" in said and counted["totals"]["by_outcome"]["preliminary-result"] == 1
             and {x["id"] for x in counted["studies"]} >= {"STUDY-A", "STUDY-B"} and MODEL in json.dumps(counted["totals"]["models_by_stage"])
             and (work / "report.html").read_text().startswith("<!DOCTYPE html>") and "<script" not in (work / "report.html").read_text())
    except AssertionError as err:
        print(f"FAIL at step {len(steps) + (0 if steps and not steps[-1][1] else 1)}: {err}")
        print(f"stand-alone example: FAIL ({sum(1 for _, good in steps if good)} steps passed)")
        return 1
    finally:
        if a.remove:
            shutil.rmtree(work, ignore_errors=True)
    if not a.remove:
        print(f"""What this run made is in {work}, outside the repository. Nothing in it is kept by the repository; delete it when you have looked.
  explorations/EXPLORATION-A/   an exploratory study: exploration-log.jsonl (every step, chained by hash), held-out-data.json (what
                                was not looked at), analyses/ and output-records/ (each analysis's script and its record), figures/,
                                notes/, preliminary-result.md (what was found, with the order of analyses and choices), review/ and
                                verdicts/, hand-over/ (the request a study starts from)
  studies/STUDY-A/              a study started from that hand-over: study-log.jsonl and a plan, at the plan stage
  studies/STUDY-B/              a study taken through its tests: analysis-plan.yaml, library.yaml (the study's library: the
                                work the plan stands on, written by `sf.py library add`), study-log.jsonl, output-records/ (the
                                simulation study, the working data, the dry run), registration-request/ (what a person
                                would be asked to approve), and a practice registration, typed here because a scratch folder
                                has no protected branch
                                {standings_shown}
                                The second is a steer's, never a registration's; the third is what git on a clone can show of a
                                merged request; the fourth is what the platform answers when `sf.py verify-acts` asks
                                it; the fifth is a local act the ledger holds. None of them can be shown here.
  studies/STUDY-C/              an estimate registered in advance: its plan, its simulation study with the seed the tool
                                drew, a practice registration, the one unblinding, the finding with the estimate and its interval,
                                and RESULT.md, the result on one phone screen
  studies/unblindings.jsonl        the record of what has been held out and unblinded, beside the studies
  knowledge-queue/              a drafted knowledge page waiting for a person, with the queue's index
  waiting.md                    what waited on a person before the practice registration (tools/waiting.py), in plain words
  report.md, report.html        what the workspace did, counted by tools/report.py: by stage and outcome, time, models
  update-pair/                  a throwaway science factory and a study repository copied from it, pinned, then updated on
                                a branch by tools/factory_update.py; PULL_REQUEST.md is the description it wrote
  gauge-stac/                   a STAC description of a synthetic gauge record (Parquet)
  explorations/EXPLORATION-G/   an exploratory study held out from that description, with a DuckDB analysis over Parquet, a marimo
                                notebook analysis with its page in figures/
  data/, request.md             the synthetic record and the request the exploratory study began with
  your-settings/library/        your library: the scientist's note's full text, kept on this machine and never in a study""")
    print(f"stand-alone example: PASS ({len(steps)} of {len(steps)} steps)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
