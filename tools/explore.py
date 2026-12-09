#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""explore: the exploring tool. It keeps the exploratory study log and holds the sandbox.

Exploring is looking at data to find out what is there. This tool does not
slow that down and holds no opinion about what is found. It runs no language
model. It makes five things true, whoever or whatever is exploring:

  1. Data is held out first. `start` records what will not be looked at
     (a window, sites, a release) before anything is looked at, and writes
     it to the record a later confirmatory study respects: the record of what
     has been unblinded, beside the studies (unblindings.jsonl), which the study
     tool reads. The data that will be explored is written there too, as
     explored, so the study tool treats it as already seen.
  2. Every analysis is logged: what was run, on which data by checksum, and
     what came out, in a log that is only ever added to and is chained by
     hash like the study log (the same code: this tool imports sf.py,
     which sits beside it in tools/).
     An analysis that names what was held out, or names anything in a way the
     tool cannot confine, is refused, and the refusal is logged. An analysis runs
     in a scratch folder that holds only what its command names.
  3. Choices are recorded with their alternatives and what they rest on,
     and the log keeps when: the preliminary result sets every choice beside the analyses
     that had already run when it was written down, so a choice logged
     after the analyses it governs reads as one.
  4. It ends in a preliminary result, a note, a method or a stop. A preliminary result says what seems
     true, how it was found, how many things were tried (counted from the
     log, not remembered), which choices would change it, and a proposed
     plan for a confirmatory study. A preliminary result that quotes a decimal number that
     none of the analyses it cites printed, as a whole number and not as part
     of a longer one, and that no knowledge page recorded as read holds,
     is refused. `hand-over` writes what `sf.py start` needs, and
     `check-study` refuses a study whose held-out data is not inside what
     was held out or touches what was explored.
  5. Everything it writes says "exploring" on it. There is no command here
     that signs anything, and a preliminary result is never a finding.

The order of work the tool holds. Before the start, only knowledge is
read (`knowledge.py about`, which reads pages and never data), so that the
boundary of what is held out comes from a page and not from a guess.
`start` holds data out. `known` and `read` then write into the log what
was listed and read; the first analysis is refused until they have. Analyses,
choices and notes follow in any order. `reviewer` names who will review,
and is run by whoever coordinates, not by whoever explores. `preliminary result` records
a preliminary result, and is refused until a reviewer is named; the named reviewer
reviews it; a revised preliminary result, and a preliminary result corrected after its review, is
reviewed again. `end` as a preliminary result is refused until the preliminary result as it stands has
been reviewed, and `resolve` (the
curating agent's) is refused until the exploratory study has ended. Logs
written before the tool held this order still check out; `check-log` says
in a remark where an old log departs from it.

An exploratory study is one directory: exploration-log.jsonl, held-out-data.json,
request.md, the scripts of its analyses, output-records/, figures/, notes/, review/
(where the review agent writes), verdicts/ (the tool's copy of each
review, which is the record), the preliminary result, and hand-over/. By convention exploratory studies sit in `explorations/`
beside `studies/`, and the record is `studies/unblindings.jsonl`.

Commands.

  start          hold data out, bind the request, write the record
  fit            the coordinating agent's fit note at intake, before the
                 first analysis: how well the question suits agents, a
                 verdict, and what it needs from a person; advice that
                 blocks nothing
  known          list the knowledge that bears on the question (calls
                 knowledge.py) and log what was listed; the first analysis
                 is refused until this has run
  read           say which concepts were read and what each changes
  run            run one script on working data; logged with checksums
  recheck        run a logged analysis again, on the same files by checksum,
                 and compare the output; adds nothing to the log (for the
                 review agent), and says what was pinned
  choice         a choice, its alternatives, what it rests on
  note           something missing or wrong in the data or the knowledge
  preliminary-result
                 record the preliminary result from a file (YAML)
  correct        replace one phrase in the recorded preliminary result
                 without a new version: no number may change, and the
                 preliminary result shows the old and the new words; a
                 correction made after a review undoes that review
  reviewer       whoever coordinates the work names who will review, before
                 a preliminary result exists; `preliminary-result` is
                 refused until this has run
  review         a reviewer named that way, who did none of the exploring,
                 records whether it found holes, in the preliminary result
                 it read, which it names by checksum
                 (--read-preliminary-result)
  ask-decision   an agent drafts the question a person is asked about a
                 reviewed preliminary result: what it shows, why it might
                 matter, what would make it unremarkable
  told-the-agent the person's decision, told to the agent in plain words:
                 worth-testing, try-something-else (a direction),
                 not-worth-testing (a reason; the exploratory study ends as
                 a preliminary result noted) or needs-an-expert (which
                 kind), recorded by that agent in the person's words;
                 standing `told the agent`
  decision       the same answer, typed by a person (practice)
  end            ended as a preliminary result, a note, a method or a stop;
                 as a preliminary result only after a person said the
                 reviewed preliminary result is worth testing
  hand-over      what `sf.py start` needs, for a confirmatory study
  check-study    a study started from the preliminary result holds out
                 what the exploratory study held out
  curation-list  open notes, for the curating agent
  resolve        a note is drafted, linked or declined
  status         where the exploratory study stands and who is next
  trail          what was tried (analyses, figures, choices, dead ends),
                 from the log
  check-log      everything re-checked from the files
  fingerprint    the log's fingerprint, to post outside the workspace
  promote        an analysis's script that proved useful becomes a method
                 under methods/<name>/: the script, the exploratory study's
                 runs of it as simulation cases, the agent's README, a test
                 file, and where it came from; a change to the factory
  contribution   who did each step, from the log: a paragraph for a paper,
                 and what the log cannot show
  selftest       the tool tests itself, attacks included

What an analysis is. A launcher the study tool knows (`{python}` followed by a
script file, or `uv run` followed by a script file), then the script's own
arguments, exactly as in a plan. A marimo notebook is such a script: run
with `uv run`, top to bottom in the order its cells depend on each other,
its printed output the analysis's (`--export html` keeps its page as a figure,
exported after the run in the same folder and sandbox). Paths in the command are read from the
exploratory study directory. The script does not run there. It runs in a scratch
folder made for that one analysis, which holds the script and the files the
command names (a file from outside the exploratory study is put under `outside/`
and the word that named it is rewritten) and the files given with
`--also-reads`, and nothing else: not the log, not the request, not a
neighbour of the script. `uv run` does not run the launcher beside the
script: before the analysis starts, uv builds a throwaway environment from the
script's own inline dependencies, from wheels only, and the script is
started with that environment's interpreter (tools/sandbox.py). What the
script prints is the analysis's output, kept by checksum; what it writes to
standard error is kept beside it and is not part of what a recheck
compares. What it writes in its folder is brought back into the
exploratory study, except into the places the tool or a reviewer keeps
(output-records/, verdicts/, review/, notes/, preliminary-results/, hand-over/, the log, the
preliminary result), and except a link, which is not followed. A picture it writes into
`figures/` (.svg, .png, .pdf, .jpg) is a figure of that analysis: the output record
lists it by checksum and a preliminary result may show it. A line `comparisons: N` in the
output says how many fits or cuts the analysis held.

What the preliminary result's number check covers. Numbers in the preliminary result's own words (not
in the proposed plan, whose numbers are proposals), in these forms: 7.7777,
.8888, 8,8888, 8.888e0, 88888e-4, with a gap before the point or after it,
with a letter or a unit glued on, with a look-alike of the point (a middle
dot, an Arabic decimal mark, a full-width digit), and as a division by a
power of ten (77777/10000); and a whole number given as a share (105
percent, 105%). Each must be printed, digit for digit, whole and in that
form, by an analysis the preliminary result cites, or stand in a page that was recorded as
read and lies in a wiki `known` listed. A page the explorer or any role
could have written (in the exploratory study, in a role's own place, in a queue
of drafts, in a study's folder, even inside a listed wiki) backs nothing.
Other whole numbers, other fractions, and numbers written out in words are
not checked: the list above is the whole of what is read.

What keeps held-out data out of an analysis, in four layers, and what does not.

  What an analysis can be given at all. An analysis is given the exploratory study's own
  files and files in the places the exploratory study declared as working data
  when it started (`start --working-data`), and nothing else. A file that
  is in neither is refused whatever it holds. The declaration is the first
  event of the log, a place that is or holds a held-out path cannot be
  declared, and the preliminary result and the hand-over show what was declared. This,
  and not the reading of what a file holds, is the defence: data nobody
  declared as working data is not there to be named.

  Before an analysis runs, the tool also reads every word of the command and
  every file the analysis would be given: a second line, for held-out data
  that got into the working data by mistake. It refuses a word that is a
  held-out path, site or release, or a date inside the held-out window;
  a site is matched the ways people write it (`USGS-06935965` held out
  also refuses the bare `06935965`). A script or text file that names any
  of those things is refused, and so is a JSON data file whose `window`, or
  whose times, fall inside the held-out window. Dates are read in these
  forms: year, month and day with a hyphen, a slash or a point between
  them, with or without leading zeros; the same eight digits run together;
  day or month first with the year last; a month by its English name; with
  any look-alike of a hyphen; as a key of a JSON mapping; and, under a time
  key of a JSON file, a number that is seconds or milliseconds since 1970.
  Not read: a day of the year, a week number, a month in another language,
  another calendar, a number that is a time outside a time key, and
  anything that is not text. Whatever could reach a file the tool did not
  read is refused outright and not interpreted: a folder, a pattern
  (* ? [ ] { }), a tilde path, a variable ($NAME), several paths joined
  into one word, and a path that leaves the exploratory study and is not an
  existing file.

  While it runs, the script is in the scratch folder described above, with
  an environment the tool builds: a fixed short list, and nothing of the
  caller's (no UV_ variable, no certificate setting, no cache folder), so
  no variable can hand it a path or widen what it may open. On Linux with
  Landlock (kernel 5.13 or later), and on macOS with Seatbelt, the kernel
  keeps the script, and every process it starts, from opening anything but
  that folder, the system's own folders and its interpreter, and from
  writing anywhere but that folder; Seatbelt also keeps it off the network. The sandbox is tried before the script starts: a file put outside
  for the purpose, the exploratory study, its log, this tool and every held-out
  path must be unreadable, and the tool's own environment and folder
  unwritable. The output record records that trial and what the script could
  read and write: `kernel` (landlock or seatbelt), or `scratch-only` with
  the reason. On a machine that has either, a sandbox that cannot be put up or does not
  hold is a refusal, never an analysis that runs without it. The exploratory study
  log is held for as long as the script runs; the study tool, this tool
  and the knowledge tool refuse a command with a running analysis or a plan's
  step anywhere above it; and the script's keeper ends whatever it left
  running before the analysis is logged.

  After it has run, the tool reads what the analysis printed and every file it
  left, the same way. Output or a file that crosses the sandbox spoils the
  exploratory study (no preliminary result and no hand-over can come from it), and that output
  is withheld: it is neither kept nor shown. A change to the exploratory study
  itself made from inside the script, the log included, spoils it too, and
  the log is put back as it stood.

  What it cannot do, said plainly. One user on one machine cannot be sandboxed
  from their own files by a program they run. Where there is no kernel
  sandbox (macOS, Windows, an old kernel) a script can open and write any
  path its user can, the tools and the environments they run from
  included; the tool compares those before and after each such analysis and
  spoils the exploratory study when they changed, which catches a careless script
  and not a careful one, and it catches held-out data only when a date or
  a name comes back in the output: a script that prints a mean of held-out
  rows and no date is not caught. `status`, the preliminary result and the hand-over say
  how many analyses ran that way. With the kernel sandbox, the script can still
  use the network, read what is kept in the system's folders (/etc, /usr),
  leave a file in shared memory (/dev/shm, which Python's multiprocessing
  needs; the output record lists what appeared there), and ask a service that
  listens on a socket file to act for it. Data in the declared working
  places under a date spelling the list above does not name is not caught
  by the second line. A site under a wholly different name is not matched.
  And nothing here sees an analysis made outside the tool. Against all of that
  the barrier is instruction and the log. Names of who did what are typed,
  not proven, as in the study tool: the rule that a review comes from a
  reviewer named before the preliminary result existed stops a name invented at the
  review, not a person or a process that types two names. A review names
  the preliminary result the reviewer read by its checksum (`--read-preliminary-result`), so a verdict
  never stands for words changed while the reviewer worked.

Usage: explore.py <command> --exploration DIR [...]; explore.py selftest
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import ast  # noqa: E402
import contextlib  # noqa: E402
import ctypes  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import tomllib  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent


def _load(name: str, path: Path):
    """Another tool of this package, loaded by its path: nothing is copied, and nothing beside this file
    can stand in for it by name."""
    spec = _source_spec(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sf = _load("sf", HERE / "sf.py")  # the log chain, the record of what has been unblinded, the launcher rule
common = sf.common  # what the tools share, the study tool's one copy
Refused = sf.Refused

WAY = "exploring"
PRELIMINARY_RESULT_STATUS = "a preliminary result, not a finding: found by exploring, tested on nothing, and it cannot be signed"  # the record's (preliminary-result.json)
# what a person reads (factory version 0.48.0): the scientist's word, a preliminary result; PRELIMINARY_RESULT_STATUS and OLD_BANNER stay so that a
# preliminary result written before is still known for one
PRELIMINARY_RESULT_STATUS_WORDS = "a preliminary result, not a finding: found by exploring, tested on nothing, and it cannot be signed off"
OLD_BANNER = "**Exploring.** This is a preliminary result, not a finding."
BANNER = ("**Exploring.** This is a preliminary result, not a finding. It was found by looking at data, every choice in it was made "
          "after looking, and it has been tested on nothing. It cannot be signed off. To become a finding it goes through "
          "a confirmatory study on the held-out data.")
OPEN_END = "9999-12-31"
TOOLS = ("sf.py", "explore.py", "knowledge.py", "system_trial.py")  # an analysis does not run these
TIME_KEYS = ("time", "t", "date", "datetime", "timestamp")
DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
# The second line of the sandbox reads dates out of text. It is not the defence (an analysis is given only the exploratory study's
# own files and the working data declared at its start); it catches held-out data that got into those by mistake.
# The forms it reads: year, month, day with a hyphen, a slash or a point between them, with or without leading zeros;
# the same eight digits run together; day or month first with the year last; a month by its English name; any
# look-alike of a hyphen; and, under a time key of a JSON file, a number that is seconds or milliseconds since 1970.
# The forms it does not read: a day of the year, a week number, a month in another language, another calendar, a
# number that is a time outside a time key, and anything that is not text.
YMD = re.compile(r"(?<![0-9A-Za-z])(\d{4})\s?[-/.]\s?(\d{1,2})\s?[-/.]\s?(\d{1,2})(?!\d)")
COMPACT = re.compile(r"(?<![0-9A-Za-z])(\d{4})(\d{2})(\d{2})(?![0-9A-Za-z])")
DMY = re.compile(r"(?<![0-9A-Za-z])(\d{1,2})\s?[-/.]\s?(\d{1,2})\s?[-/.]\s?(\d{4})(?!\d)")
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
NAMED = re.compile(r"(?<![0-9A-Za-z])(?:(\d{1,2})(?:st|nd|rd|th)?[\s.-]*(" + "|".join(MONTHS) + r")[a-z]*[\s.,-]*(\d{4})"
                   r"|(" + "|".join(MONTHS) + r")[a-z]*[\s.-]*(\d{1,2})(?:st|nd|rd|th)?[\s.,-]*(\d{4})"
                   r"|(\d{4})[\s.-]*(" + "|".join(MONTHS) + r")[a-z]*[\s.-]*(\d{1,2}))(?![0-9])", re.I)
HYPHENS = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d\u2043"), "-")
OUTCOMES = ("preliminary-result", "note", "method", "stop", "preliminary-result-noted")  # preliminary-result-noted: a person said the reviewed preliminary result is not worth testing; not a failure
DECISION_ANSWERS = ("worth-testing", "try-something-else", "not-worth-testing", "needs-an-expert")  # a person's answer to a reviewed preliminary result
DECISION_NEEDS = {"try-something-else": "direction", "not-worth-testing": "reason", "needs-an-expert": "expertise"}  # what each answer says in words
# The routes of a decision. Told to the agent (the default): the person tells the agent in plain words and the agent records them
# (`told-the-agent`), standing `told the agent`. Typed: practice. An older log may hold one recorded from a comment (before
# 0.41.0) or a merged pull request (before 0.42.0): each is read as the steer it was, and nothing asks the platform about it.
TOLD_ROUTE, TOLD = sf.TOLD_ROUTE, sf.TOLD
COMMENT, COMMENT_FOUND = "comment", "comment recorded, person not verified"
QUESTION_KEYS = ("what_the_preliminary_result_shows", "why_it_might_matter", "what_would_make_it_unremarkable")
QUESTION_OPTIONAL = ("options",)  # the ways on the preliminary result sets out for the person, none chosen
VERDICTS = ("holes-found", "no-holes-found")
open_notes = sf.open_notes  # notes are held once, in the study tool (tools/parts/sf/shared.py), for both ways of working
FIGURES = (".svg", ".png", ".pdf", ".jpg", ".jpeg")  # what an analysis may leave in figures/ as a picture
# Notebooks. A marimo notebook is a Python file that runs as a script; the tool names this marimo when it exports a page, so
# that what it writes is the same on every machine.
MARIMO = "marimo==0.26.0"
MARIMO_CACHE = "__marimo__"  # where marimo keeps a notebook's outputs beside it; never kept in an exploratory study
PAGE = ".html"               # a notebook's exported page: a figure a person opens in a browser, kept by checksum
# A notebook's exported page is a second run of the notebook (marimo runs its cells again to draw the page, with
# `mo.running_in_notebook()` true), after the analysis, in the same folder and sandbox. It can show what the analysis never printed, so
# it is a figure to look at and never a source of numbers: only the analysis's printed output is quotable (A5-07).
SECOND_RUN = ("a second run of the notebook, as marimo draws its page, after the analysis and in the same folder and sandbox: it may show "
              "what the analysis never printed, so nothing on it is quotable; the analysis's numbers are what it printed")
NEW_NOTEBOOK = (f'# /// script\n# requires-python = ">=3.11"\n# dependencies = ["{MARIMO}"]\n# ///\nimport marimo\n\n'
                'app = marimo.App()\n\n\n@app.cell\ndef _():\n    import marimo as mo\n    return (mo,)\n\n\n'
                'if __name__ == "__main__":\n    app.run()\n')
ID_PREFIX = re.compile(r"^[A-Za-z]{2,10}[-_:]")      # the agency in front of a site number (USGS-, usgs:)
COMPARISONS = re.compile(r"^comparisons:\s*(\d+)\s*$", re.I | re.M)
DEPTHS = ("whole", "skimmed")
NOT_THE_WORK = ("review.verdict", "note.resolved", "handed.over", "reviewer.named", "decision.asked", "decision.requested", "decision.recorded",
                "decision.verification", "fit.noted", "reviews.ended", "judgement.asked", "judgement.answered", "early.answered")  # kinds that do not make their actor part of the exploring (two of them in older logs only)
# An analysis runs in a scratch folder of its own, which holds its script and the files its command names and nothing else.
PATTERN = set("*?[]{}")  # what a script could expand into names the tool never read
JOINS = re.compile(r"[,:;@|]")  # what joins several paths into one word, or hides one behind a sign
KEPT_FILES = ("exploration-log.jsonl", "held-out-data.json", "request.md", "preliminary-result.json", "preliminary-result.md", "curation-list.json", "contribution.md", "contribution.json")
KEPT_PLACES = ("output-records", "verdicts", "notes", "preliminary-results", "hand-over", "review", "outside", "decision", "decision-request", "judgement")  # where an analysis leaves nothing
PLACES_OF_THE_LAUNCHER = ("UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR", "UV_TOOL_DIR", "UV_TOOL_BIN_DIR", "UV_PYTHON_BIN_DIR",
                          "UV_CONFIG_FILE", "UV_PYTHON", "UV_INSTALL_DIR")  # variables whose whole purpose is to name a path
SYSTEM_FOLDERS = ("/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/libx32", "/etc", "/opt", "/nix", "/proc", "/sys",
                  "/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", "/dev/tty", "/run/systemd/resolve")
CONFINED_BY_THE_KERNEL = "kernel"   # the kernel sandbox (Landlock or Seatbelt) was applied and tried: the script could open the system's folders, its interpreter and its scratch folder, nothing else
SCRATCH_ONLY = "scratch-only"       # no kernel sandbox here: the script ran in a scratch folder and could still open a path it built itself
AFTER_END = ("note.resolved", "handed.over", "review.verdict", "method.promoted")
PRELIMINARY_RESULT_KEYS = ("summary", "estimate", "what_seems_true", "how_it_was_found", "evidence", "choices_that_would_change_it", "choices_that_would_not",
             "pitfalls", "proposed_plan")
ESTIMATE_KEYS = ("value", "low", "high", "level", "units", "analysis")  # the preliminary result's headline: the estimate and its interval, from one analysis
SUMMARY_KEYS = ("seems_true", "how_strong", "cannot_settle")  # the preliminary result in a minute, at the top of preliminary-result.md, for the person's decision
SUMMARY_WORDS = 150
PRELIMINARY_RESULT_OPTIONAL = ("what_does_not_hold", "open_explanations", "figures", "published", "sections")  # sections: those the settings add (0.49.0)  # published: missing is a warning, never a refusal
# words that mislead the person the preliminary result is for, and what to write in their place
MISLEADING = (
    (re.compile(r"\bsampling intervals?\b", re.I),
     "`sampling interval` reads as the time between samples; write `confidence interval` and say which model it comes from"),
    (re.compile(r"\bunflagged\b|\bwithout a flag\b|\bnot flagged(?=\s*(?:[,.;:)]|$))", re.I),
     "`unflagged` and `not flagged` read as fully clean; say the flag's value (for example `reach_q equal to 1`), and if no "
     "observation in the record is at the flag's clean value, say that"),
)
PLAN_STUB_KEYS = ("question", "quantity_estimated", "difference_that_matters", "rule_sketch")


class Exploration(sf.Study):
    """An exploratory study is a directory with a log, like a study; the log is the study tool's chain under another name."""

    def __init__(self, d):
        super().__init__(d)
        self.log = self.d / "exploration-log.jsonl"
        self.held_out_data_path = self.d / "held-out-data.json"

    @contextlib.contextmanager
    def held(self):
        """The exploratory study log, held for one writer. An analysis holds it for as long as its script runs, so a command
        of this tool started meanwhile (from inside the script, or beside it) is refused and does not wait."""
        self.d.mkdir(parents=True, exist_ok=True)
        with self.log.open("a+") as f:
            if sf.fcntl:
                for attempt in range(60):
                    try:
                        sf.fcntl.flock(f, sf.fcntl.LOCK_EX | sf.fcntl.LOCK_NB)
                        break
                    except OSError:
                        time.sleep(0.05)
                else:
                    raise Refused("the exploratory study log is held: an analysis is running in this exploratory study, and no command writes "
                                  "to the exploratory study until it has ended. An analysis does not call the tools")
            yield f

    def add(self, actor: str, kind: str, data: dict) -> dict:
        self.check_actor(actor)
        if sf.PLATFORM_ACTOR.fullmatch(actor or ""):
            raise Refused("an actor `platform:<host>` writes nothing into an exploratory study: everything is written by human:<id> or agent:<id>")
        with self.held() as f:
            ev = self.read_held(f)
            if any(e["kind"] == "exploration.ended" for e in ev) and kind not in AFTER_END:
                raise Refused("this exploratory study has ended; a new question is a new exploratory study that cites it")
            return self._append(f, actor, kind, {"way": WAY, **data})

    def started(self) -> dict:
        ev = self.events()
        if not ev or ev[0]["kind"] != "exploration.started":
            raise Refused("this exploratory study is not started: `start` holds data out before anything is looked at")
        return ev[0]

    def held_out(self) -> dict:
        return self.started()["data"]["held_out"]

    def record(self) -> Path:
        """The record of what has been unblinded that this exploratory study wrote to, beside the studies."""
        return Path(os.path.normpath(self.d / self.started()["data"]["record"]["path_from_exploration"]))


# ---- small helpers --------------------------------------------------------
def write_json(p: Path, obj: dict) -> str:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"way": WAY, **obj}, indent=1, sort_keys=False) + "\n")
    return sf.sha_file(p)


def parse_window(text: str | None) -> dict | None:
    """START:END as two ISO dates; an empty END means the window is open and runs on from START."""
    if not text:
        return None
    a, _, b = str(text).partition(":")
    w = sf.window_of({"start": a.strip(), "end": (b.strip() or OPEN_END)})
    if w is None:
        raise Refused(f"`{text}` is not a window: write START:END as dates (2025-04-28:2026-04-27), or START: for one that stays open")
    return {**w, "open_ended": not b.strip()} if not b.strip() else w


def parse_subject(text: str) -> dict:
    """key=value,key=value: the thing the data is about, in the same form as a plan's `pair`."""
    out = {}
    for part in str(text or "").split(","):
        k, eq, v = part.partition("=")
        if not eq or not k.strip() or not v.strip():
            raise Refused("`--subject` is key=value,key=value (for example site=HARBOUR-1,sensor=B): "
                          "the same keys a plan's `pair` will carry, because the record matches on them")
        out[k.strip()] = v.strip()
    return out


def core(w) -> dict | None:
    """A window as the study tool reads one: its two dates and nothing else."""
    return {"start": w["start"], "end": w["end"]} if isinstance(w, dict) and "start" in w and "end" in w else w


def subject_key(subject: dict) -> str:
    return sf.subject_key({}, {"pair": subject})


def in_window(day: dt.date, w: dict | None) -> bool:
    return bool(w) and w["start"] <= day.isoformat() <= w["end"]


def windows_of(sa: dict) -> list:
    """Every window this exploratory study must not look into: its own, and those other exploratory studies held out for the same subject."""
    return [w for w in [sa.get("window")] + list(sa.get("also_held_out") or []) if w]


def in_any(day: dt.date, sa: dict) -> bool:
    return any(in_window(day, w) for w in windows_of(sa))


def dates_in(text: str) -> list:
    """Every date a piece of text holds, in the forms listed beside YMD above. A form that could be read two ways
    (3/4/2025) is read both ways."""
    import unicodedata
    text = unicodedata.normalize("NFKC", text).translate(HYPHENS)
    out = []

    def add(y, m, d) -> None:
        try:
            out.append(dt.date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for m in YMD.finditer(text):
        add(m.group(1), m.group(2), m.group(3))
    for m in COMPACT.finditer(text):
        if 1900 <= int(m.group(1)) <= 2200:
            add(m.group(1), m.group(2), m.group(3))
    for m in DMY.finditer(text):
        add(m.group(3), m.group(2), m.group(1))
        add(m.group(3), m.group(1), m.group(2))
    for m in NAMED.finditer(text):
        g = m.groups()
        if g[0]:
            add(g[2], MONTHS.index(g[1].lower()) + 1, g[0])
        elif g[3]:
            add(g[5], MONTHS.index(g[3].lower()) + 1, g[4])
        else:
            add(g[6], MONTHS.index(g[7].lower()) + 1, g[8])
    return out


def date_of_a_number(n) -> dt.date | None:
    """A number under a time key that is seconds or milliseconds since 1970, or eight digits of a date, as a date."""
    try:
        if isinstance(n, bool) or not isinstance(n, (int, float)) or n != n:
            return None
        if isinstance(n, int) and 19000101 <= n <= 22001231:
            return dt.date(n // 10000, n // 100 % 100, n % 100)
        seconds = n / 1000 if n >= 1e11 else n
        if 3e8 <= seconds <= 8e9:
            return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).date()
    except (ValueError, OverflowError, OSError):
        return None
    return None


# A month written as a year and a month (2026-08, 2026/08) is how a monthly record dates its rows, and no form above
# reads it. It is read only against the cut-off of a release, never against a window.
YEAR_MONTH = re.compile(r"(?<![0-9A-Za-z])(\d{4})[-/](\d{1,2})(?![0-9]|[-/.]\d)")


def past_cut_off(text: str, cut: str) -> list:
    """The dates and months a text holds that fall after a release's cut-off, in the forms `dates_in` reads and as a year
    and a month: a month is past the cut-off when its first day is."""
    import unicodedata
    out = {d.isoformat() for d in dates_in(text) if d.isoformat() > cut}
    for m in YEAR_MONTH.finditer(unicodedata.normalize("NFKC", text).translate(HYPHENS)):
        y, mo = int(m.group(1)), int(m.group(2))
        if 1000 <= y <= 2999 and 1 <= mo <= 12 and dt.date(y, mo, 1).isoformat() > cut:
            out.add(f"{y:04d}-{mo:02d}")
    return sorted(out)


_part("dates")  # tools/parts/explore/dates.py: the one reader of the dates of a data file's rows, and the sandbox's reading of text, JSON and Parquet


_part("analyses")  # tools/parts/explore/analyses.py: an analysis run in a scratch folder of its own, and marimo notebooks


# ---- commands -----------------------------------------------------------
def cmd_start(x: Exploration, a) -> None:
    if x.log.exists():
        raise Refused("this exploratory study is already started")
    if not str(a.question).strip().endswith("?"):
        raise Refused("the question is not a question: `--question` is one sentence ending in a question mark")
    x.check_actor(a.by)
    working = parse_window(a.working_window)
    studies = Path(os.path.abspath(a.studies)) if a.studies else x.d.parent.parent / "studies"
    if studies.resolve() != (x.d.parent.parent / "studies").resolve():
        raise Refused(f"`--studies {a.studies}` names a record other than the workspace's own ({x.d.parent.parent / 'studies'}): what an "
                      "exploratory study explored and held out goes on the record the studies of the workspace read, so a record of the "
                      "caller's choosing would hide it from them (A4-09). Nothing was started")
    studies_here = studies
    if getattr(a, "held_out_data", None) and a.nothing_held_out:
        raise Refused("`--held-out-data` names what is held out, and `--nothing-held-out` says nothing is; choose one")
    if not getattr(a, "held_out_data", None) and not str(a.nothing_held_out or "").strip():
        raise Refused("an exploratory study says what it holds out before it analyses: name a proposal of the held-out data made from metadata only "
                      "(`--held-out-data PROPOSAL`, written by `tools/held_out.py propose`), or say why nothing can be held out "
                      "(`--nothing-held-out REASON`). Nothing was started")
    window, sites, releases, cut, why, fresh, prop = None, [], [], None, a.nothing_held_out, None, None
    if a.nothing_held_out:
        how = "nothing"
        if not a.subject:
            raise Refused("`--subject` says what the data is about (key=value,key=value): with no held-out data no proposal names it")
        subject = parse_subject(a.subject)
    else:  # what is held out is the proposal's, every part of it: its kind, its window, sites or release, its cut-off and its reason
        fpath = Path(os.path.abspath(a.held_out_data))
        prop, wrong = held_out_data_problems(fpath, studies_here)
        if wrong:
            raise Refused("the proposal of the held-out data does not check out: " + "; ".join(wrong) + ". Nothing was started")
        kinds, rule = held_out_tool().KINDS, prop.get("rule") or {}
        how, need = kinds[prop["kind"]][2], kinds[prop["kind"]][3]
        if need == "window":
            window = parse_window(f"{rule['from']}:{rule.get('until') or ''}")
        elif need == "sites":
            sites = [str(s) for s in prop["members"]]
        elif need == "releases":
            releases = [str(rule["release"])] if prop["kind"] == "next-release" else [str(r) for r in rule.get("records") or []]
        cut = str(rule["cut_off"]) if prop["kind"] == "next-release" and rule.get("cut_off") else None
        why = prop.get("why_it_suits")
        subject = {str(k): str(v) for k, v in (prop.get("subject") or {}).items()} if isinstance(prop.get("subject"), dict) else None
        if not subject:
            raise Refused("the proposal names no subject (key and value) the record can match on; nothing was started")
        if a.subject and subject_key(parse_subject(a.subject)) != subject_key(subject):
            raise Refused(f"`--subject {a.subject}` is not the subject of the proposal ({', '.join(f'{k}={v}' for k, v in subject.items())}): "
                          "an exploratory study holds out its proposal's data, of its proposal's subject. Nothing was started")
        fresh = {"file": str(fpath), "sha256": sf.sha_file(fpath), "kind": prop["kind"], "kind_in_words": prop["kind_in_words"],
                 "proposed_by": (prop.get("proposed") or {}).get("by"), "proposed_at": (prop.get("proposed") or {}).get("at")}
    if window and working and sf.windows_overlap(core(working), core(window)):
        raise Refused("the working window and the held-out window overlap: data that is explored cannot also be held out")
    stac_bound = None
    if prop and prop.get("stac"):  # the Items the proposal bound, by the checksums of their files: what the sandbox checks an analysis against
        stx = prop["stac"]
        sums = lambda its: {v["sha256"]: i["id"] for i in its or [] for v in (i.get("assets") or {}).values() if v.get("sha256")}  # noqa: E731
        stac_bound = {"collection": stx.get("collection"), "query": stx.get("query"), "held_out_items": sums(stx.get("items")),
                      "working": {k: v for k, v in sums(stx.get("working_items")).items() if k not in sums(stx.get("items"))}}
    if cut and working and working["end"] > cut:
        raise Refused(f"the working window runs to {working['end']}, past the cut-off of the release ({cut}): what is explored is the data as it stands")
    request = Path(a.request).resolve() if a.request else None
    if request is None or not request.is_file():
        raise Refused("`--request` names the request this exploratory study answers, in the scientist's own words; it is bound by checksum")
    own = sf.own_claim_for(a.from_own_claim) if getattr(a, "from_own_claim", None) else None  # factory version 0.55.0
    if (studies / x.d.name).exists():
        raise Refused(f"a study directory named {x.d.name} exists beside the record; an exploratory study and a study do not share a name")
    record = studies / "unblindings.jsonl"
    key = subject_key(subject)
    for ln in record_lines(record):  # what was already opened or explored cannot be held out now
        if ln.get("key") == key and window and sf.windows_overlap(ln.get("window"), core(window)):
            raise Refused(f"the record of what has been unblinded says this subject and an overlapping window were already "
                          f"{'explored' if ln.get('kind') == 'explored' else 'opened'} by {ln.get('study')}: data that has been "
                          "looked at cannot be held out")
    others = []
    for ln in record_lines(record):  # what another exploratory study held out for this subject is sandboxed here too
        if ln.get("kind") == "held-out" and ln.get("subject") == key and (ln.get("held_out") or {}).get("window"):
            w = ln["held_out"]["window"]
            if working and sf.windows_overlap(core(working), core(w)):
                raise Refused(f"{ln.get('exploration')} held out {w['start']} to {'onward' if w.get('open_ended') else w['end']} for this subject, and "
                              "the working window given here reaches into it: what one exploratory study held out, another does not explore")
            if w != window and w not in others:
                others.append(w)
        if ln.get("kind") == "held-out" and ln.get("subject") == key and (ln.get("held_out") or {}).get("cut_off"):
            c = ln["held_out"]["cut_off"]
            if working and working["end"] > c:
                raise Refused(f"{ln.get('exploration')} held out the release after {c} for this subject, and the working window given here "
                              "runs past it: what one exploratory study held out, another does not explore")
    paths = [os.path.abspath(p) for p in a.held_out_data_path or []]
    places = []  # where the working data is, outside the exploratory study: the only outside files an analysis may be given
    for given in getattr(a, "working_data", None) or []:
        q = Path(os.path.abspath(given)).resolve()
        if not q.exists():
            raise Refused(f"`--working-data {given}` names nothing that exists: it is the file or the folder that holds the data to explore")
        if x.d.resolve().is_relative_to(q) or studies.resolve().is_relative_to(q) or q.is_relative_to(studies.resolve()):
            raise Refused(f"`--working-data {given}` holds the exploratory study itself or the studies: name the folder or the file the "
                          "working data is in, and nothing wider")
        if any(Path(p).resolve() == q or Path(p).resolve().is_relative_to(q) or q.is_relative_to(Path(p).resolve()) for p in paths):
            raise Refused(f"`--working-data {given}` is, holds or lies in a held-out path: data that is held out is not working data")
        inside = sf.working_data_problem(x.d.parent, q)
        if inside:
            raise Refused(f"`--working-data {given}`: {inside}")
        places.append(os.path.relpath(q, x.d.resolve()))
    mine = bound_files([Path(os.path.normpath(x.d.resolve() / q)) for q in places]) if places else []
    for ln in record_lines(record):  # a release another exploratory study held out is bound to the data, whatever the subject is called
        c = (ln.get("held_out") or {}).get("cut_off") if ln.get("kind") == "held-out" else None
        if not c:
            continue
        theirs = {str(Path(q)) for q in ln.get("working_files") or []}
        if ln.get("subject") != key and not any(str(f) in theirs for f, _sha in mine):
            continue
        for f, _sha in mine:
            later, undated = release_problems_in_file(f, c)
            if later or undated:
                raise Refused(f"{ln.get('exploration')} held out the release after {c} of this data, and {f.name} holds "
                              + (f"dates past it ({', '.join(later[:3])})" if later else f"{len(undated)} row(s) the tool cannot date")
                              + ": what one exploratory study held out, another does not explore, with or without a working window. Nothing was started")
    present = [p for p in paths if Path(p).exists()]
    if present:
        raise Refused(f"held-out data is already here ({present[0]}); it is held out before it is fetched, and it is not fetched by an exploratory study")
    if stac_bound:
        for f, sha in bound_files([Path(os.path.normpath(x.d.resolve() / q)) for q in places]) if places else []:
            if sha in stac_bound["held_out_items"]:
                raise Refused(f"{f.name}, in the declared working data, is by its checksum the file of the held-out Item "
                              f"{stac_bound['held_out_items'][sha]}: data that is held out is not working data. Nothing was started")
    bound = []
    if cut:  # the data as it stands, bound by checksum: an analysis given a working file that changed afterwards is refused
        named = dict((prop or {}).get("rule", {}).get("files") or {})
        for f, sha in bound_files([Path(os.path.normpath(x.d / q)) for q in places] if places else []):
            later = past_cut_off_in_file(f, cut, {k.strip().casefold() for k in (a.time_keys or ",".join(TIME_KEYS)).split(",") if k.strip()})
            if later:
                raise Refused(f"the working data already holds dates past the cut-off of the release ({cut}) in {f.name}: "
                              f"{', '.join(later[:3])}. The cut-off is the last date of the data as it stands; nothing was started")
            if f.name in named and named[f.name] != sha:
                raise Refused(f"{f.name} is not the file the metadata describes: its sha256 is {sha[:16]}, the metadata's {str(named[f.name])[:16]}. "
                              "The release binds the data as the metadata saw it; nothing was started")
            bound.append({"path": os.path.relpath(f, x.d.resolve()), "sha256": sha})
        if named and not any(Path(b["path"]).name in named for b in bound):
            raise Refused(f"the metadata the proposal was made from names {', '.join(sorted(named))}, and none is among the working data "
                          "declared here (`--working-data`): the release binds the files the metadata describes; nothing was started")
    pages = []  # what was read before holding out: knowledge pages only, never data
    for page in getattr(a, "boundary_from", None) or []:
        f = Path(os.path.abspath(page))
        fm = knowledge_tool().front_matter(f)[0] if f.is_file() and f.suffix.lower() == ".md" else None
        if fm is None:
            raise Refused(f"`--boundary-from {page}` is not a knowledge page (a Markdown page with front matter). Before data is held "
                          "out only knowledge is read, never data: the boundary comes from a page, or it is the widest honest one")
        signed, people = knowledge_tool().signed_by(fm, "")
        pages.append({"path": os.path.relpath(f, x.d), "sha256": sf.sha_file(f), "signed": signed, "signed_by": people})
    gap = None  # data that is neither explored nor held out: nothing protects it, so say so
    if window and working and working["end"] < window["start"]:
        first = dt.date.fromisoformat(working["end"]) + dt.timedelta(days=1)
        final = dt.date.fromisoformat(window["start"]) - dt.timedelta(days=1)
        if first <= final:
            gap = {"start": first.isoformat(), "end": final.isoformat()}
    sa = {"how": how, "subject": subject, "window": window, "sites": sites, "releases": releases, "also_held_out": others,
          # 0.60.1: by its path from this folder, as the working data's places are, read through held_out_located
          "paths_from_exploration": [os.path.relpath(q, x.d.resolve()) for q in paths],
          "time_keys": [k.strip() for k in (a.time_keys or ",".join(TIME_KEYS)).split(",") if k.strip()],
          "why": why,
          "working": {"description": a.working, "window": working, "places": places}}
    if gap:
        sa["in_neither"] = gap
    if cut:
        sa["cut_off"], sa["bound"] = cut, bound
    if fresh:
        sa["held_out_data"] = fresh
    if stac_bound:
        sa["stac"] = stac_bound
    if pages:
        sa["boundary_read_from"] = pages
    x.d.mkdir(parents=True, exist_ok=True)
    for sub in ("output-records", "notes", "verdicts", "analyses", "review", "figures"):
        (x.d / sub).mkdir(exist_ok=True)
    dest = x.d / "request.md"
    text = request.read_text()
    if own is None and sf.OWN_CLAIM_HEAD in text:
        raise Refused("this request says it tests your own claim, and the start names none: start with `--from-own-claim ENTRY:CANDIDATE`, "
                      "so the reviewer is told. Nothing was started")
    if own is None and sf.confirmed_claims_hint():
        print(sf.confirmed_claims_hint(), file=sys.stderr)
    if own and sf.OWN_CLAIM_HEAD not in text:  # the request says the question tests the scientist's own claim, in the tool's words
        text = text.rstrip() + "\n\n" + sf.own_claim_paragraph(own) + "\n"
    if request != dest:
        if dest.exists() and dest.read_text() != text:
            raise Refused("the exploratory study already holds a different request.md")
    if not dest.exists() or dest.read_text() != text:
        if own:
            dest.write_text(text)
        else:
            shutil.copyfile(request, dest)
    rel_record = os.path.relpath(record, x.d)
    e = x.add(a.by, "exploration.started", {
        "id": a.id, "question": a.question, "request": {"file": "request.md", "sha": sf.sha_file(dest)}, **({"own_claim": own} if own else {}),
        "held_out": sa, "record": {"path_from_exploration": rel_record}, "tool": sf.sha_file(Path(__file__).resolve())})
    write_json(x.held_out_data_path, {"exploration": a.id, "held_out": sa, "started": f"{e['seq']}:{e['hash']}",
                                  "says": "what this exploratory study does not look at; an analysis that names it is refused"})
    studies.mkdir(parents=True, exist_ok=True)
    mark = f"{e['seq']}:{e['hash']}"
    lines = []
    if how != "nothing":
        lines.append({"way": WAY, "kind": "held-out", "exploration": a.id, "exploration_dir": x.d.name, "subject": key,
                      "held_out": {"how": how, "window": window, "sites": sites, "releases": releases, **({"cut_off": cut} if cut else {})},
                      **({"working_files": sorted(str(Path(os.path.normpath(x.d.resolve() / b["path"]))) for b in bound)} if cut else {}),
                      **({"collection": stac_bound["collection"]} if stac_bound and stac_bound.get("collection") else {}),
                      "at": e["at"], "started": mark})
    explored = {"way": WAY, "kind": "explored", "study": a.id, "dir": x.d.name, "test": WAY, "key": key,
                "at": e["at"], "started": mark, **({"collection": stac_bound["collection"]} if stac_bound and stac_bound.get("collection") else {})}
    if working:
        explored["window"] = {"start": working["start"], "end": working["end"]}
    elif cut:  # what is explored is the data as it stands, up to the cut-off (A4-14): the release after it was not explored
        explored["window"] = {"start": "0001-01-01", "end": cut}
    lines.append(explored)  # the study tool reads `key` and `window`: a study that holds this out is marked exploratory
    with record.open("a") as rec:
        for ln in lines:
            rec.write(json.dumps(ln, sort_keys=True) + "\n")
        rec.flush()
        os.fsync(rec.fileno())
    print(f"started {a.id} ({WAY}). Held out: {how}"
          + (f", {'from ' + window['start'] + ' onward' if window.get('open_ended') else window['start'] + ' to ' + window['end']}" if window else "")
          + (", sites " + ", ".join(map(str, sites)) if sites else "") + (", " + ", ".join(map(str, releases)) if releases else "")
          + (f", after the cut-off {cut}, with {len(bound)} working file(s) bound by checksum" if cut else "")
          + f". Written to {rel_record}. Next: `known` and `read`, then run analyses.")
    if gap:
        print(f"Note: {gap['start']} to {gap['end']} is neither explored nor held out. Nothing protects it: a later study "
              "cannot hold it out as unseen unless nobody looks at it, and this tool will not stop an analysis there.")


def knowledge_tool():
    return _load("knowledge", HERE / "knowledge.py")


def held_out_tool():
    return sys.modules.get("held_out_data") or _load("held_out_data", HERE / "held_out.py")


def held_out_data_problems(path: Path, studies: Path) -> tuple:
    """(the proposal, what is wrong): the proposal of the held-out data that this start holds out is on the record beside the
    studies, byte for byte, and checks out; it is not a random hold-out, whose members are drawn only at a registration."""
    tool = held_out_tool()
    try:
        prop = tool.load(path)
        found = tool.problems(path, studies)
    except tool.Refused as r:
        return None, [str(r)]
    if prop["kind"] == "random":
        found.append("a random hold-out is drawn only at the registration of a confirmatory study, from the merge commit GitHub creates for the registration "
                     "request, so nobody can choose its members; an exploratory study cannot held out members not yet drawn. Name the proposal in "
                     "a confirmatory study's plan (`data.held_out.held_out_data`), or held out another kind here")
    return prop, found


def cmd_known(x: Exploration, a) -> None:
    start = x.started()
    k = knowledge_tool()
    bundles = list(dict.fromkeys([Path(b).resolve() for b in a.bundle or []] + (k.bases_of(Path(a.factory)) if getattr(a, "factory", None) else [])))
    if a.bundle is None and not getattr(a, "factory", None):
        raise Refused("name a wiki (--wiki DIR) or a factory whose knowledge bases are read (--factory DIR)")
    found = k.about(a.question or start["data"]["question"], bundles, [Path(d) for d in a.drafts or []],
                    tags=a.tag or [])
    x.add(a.by, "knowledge.listed", {
        "question": a.question or start["data"]["question"], "bundles": [os.path.relpath(b, x.d) for b in bundles],
        "bases": [{key: info.get(key) for key in ("name", "kind", "reference", "source", "commit", "sha256")}
                  for info in (k.base_info(b) for b in bundles)],
        "drafts": [os.path.relpath(d, x.d) for d in a.drafts or []],
        "concepts": [{k_: c[k_] for k_ in ("path", "sha256", "type", "status", "signed", "signed_by", "why")} for c in found]})
    print(k.render(found))
    print(f"\nlisted {len(found)} concept(s) in the exploratory study log ({WAY}). Read each one that bears on the question, "
          "then record what it changes with `read --concept <the path as listed above, or the file>`."
          + (" The first analysis waits for a `read`." if found else " Nothing was listed, so the first analysis does not wait for a `read`."))


def listed_file(x: Exploration, ev: list, concept: str):
    """The file behind a concept named the way `known` prints it (repository/wiki/path), or by its path below a listed wiki."""
    k = knowledge_tool()
    for e in reversed(ev):
        if e["kind"] != "knowledge.listed":
            continue
        for rel in list(e["data"].get("bundles") or []) + list(e["data"].get("drafts") or []):
            root = Path(os.path.normpath(x.d / rel))
            if not root.is_dir():
                continue
            if (root / concept).is_file():
                return root / concept
            for p, _fm, _body in k.concepts(root):
                if k.shown(root, p) == concept:
                    return p
    return None


def cmd_read(x: Exploration, a) -> None:
    x.started()
    k = knowledge_tool()
    depth = getattr(a, "depth", None) or "whole"
    if depth not in DEPTHS:
        raise Refused(f"`--depth` is one of {DEPTHS}: say whether the page was read whole or skimmed")
    f = Path(os.path.abspath(a.concept))  # the path as it was given: a link is not followed, so one page has one spelling in the log
    if not f.is_file():
        f = listed_file(x, x.events(), str(a.concept))
    if f is None or not f.is_file():
        raise Refused(f"the concept {a.concept} does not exist: give the path `known` printed for it, its path below the wiki, or the file")
    fm, _body = k.front_matter(f)
    fm = fm or {}
    signed, by = k.signed_by(fm, _body)
    sha = sf.sha_file(f)
    # A page the search did not list may be read too (one a listed page leans on, say): it is recorded, and the preliminary result says
    # that the search did not list it, so a reader can see the list was not the whole of the reading.
    listed = any(c.get("sha256") == sha and Path(str(c.get("path"))).name == f.name
                 for e in x.events() if e["kind"] == "knowledge.listed" for c in e["data"].get("concepts") or [])
    roots = [Path(os.path.normpath(x.d / rel)).resolve() for e in x.events() if e["kind"] == "knowledge.listed" for rel in e["data"].get("bundles") or []]
    home = next((r for r in roots if f.resolve().is_relative_to(r)), None)
    base = k.base_info(home) if home else {"name": None, "commit": None}
    x.add(a.by, "knowledge.read", {"path": os.path.relpath(f, x.d), "sha256": sha, "status": k.status_of(fm, _body),
                                   "signed": signed, "signed_by": by, "takes": a.takes, "depth": depth, "listed": listed,
                                   "base": base["name"], "base_commit": base.get("commit")})
    print(f"read: {f.name} ({'signed by ' + ', '.join(by) + ', ' + k.NO_RESPONSIBLE_SCIENTIST_LIST if signed else 'NOT SIGNED, status ' + str(k.status_of(fm, _body))}), "
          f"recorded ({WAY})" + ("" if listed else "; the search did not list it, and the preliminary result will say so"))


def cmd_run(x: Exploration, a) -> None:
    ev = x.events()
    start = x.started()
    sa = held_out_located(start["data"]["held_out"], x)
    if breached(ev):
        raise Refused("this exploratory study is spoiled: held-out data reached it (see held-out.reached in the log). Nothing more is looked at here")
    if not last(ev, "knowledge.listed"):
        raise Refused("nothing has been looked up yet: run `known` first, so the exploring starts from what is already known")
    if not last(ev, "knowledge.read") and any(e["data"]["concepts"] for e in ev if e["kind"] == "knowledge.listed"):
        raise Refused("pages were listed and none is recorded as read: read what is known and record what each page changes "
                      "with `read`, then run analyses. Listing is not reading")
    argv = [str(w) for w in (a.argv[1:] if a.argv and a.argv[0] == "--" else a.argv or [])]
    if not argv:
        raise Refused("an analysis is `analysis ... -- LAUNCHER SCRIPT [arguments]`")
    if not str(a.why or "").strip():
        raise Refused("`--why` says what this analysis is trying to find out; the count of things tried is the count of analyses")
    launcher, script = sf.launch(argv)
    if launcher is None:
        raise Refused(f"{script}. An analysis is {sf.LAUNCHERS}, then the script's own arguments")
    if not (x.d / script).is_file():
        raise Refused(f"the script `{script}` does not exist (paths are read from the exploratory study directory)")
    if (x.d / script).resolve().parent == HERE and (x.d / script).resolve().name in TOOLS:
        raise Refused(f"`{script}` is a tool of this package, not an analysis: the study tool, this tool and the knowledge tool are "
                      "called by a role under its own name, never from inside an analysis")
    here = held_out_present(sa)
    if here:
        raise Refused(f"held-out data is in the workspace ({here[0]}); an exploratory study does not fetch it and does not run beside it")
    notebook = script.endswith(".py") and marimo_notebook((x.d / script).read_text(errors="replace"))
    export = getattr(a, "export", None)
    if export not in (None, "html"):
        raise Refused("`--export` takes one value, html: the notebook's page, exported after the run inside the sandbox")
    if export and not notebook:
        raise Refused(f"`--export html` is for a marimo notebook, and `{script}` is not one (`import marimo`, `app = marimo.App()`, cells under `@app.cell`)")
    if notebook and not (launcher == "uv run" and declares_marimo((x.d / script).read_text(errors="replace"))):
        raise Refused(f"`{script}` is a marimo notebook: it runs as an analysis with `uv run`, and its inline dependencies (the `# /// script` "
                      f"block) name marimo, such as \"{MARIMO}\", so that the interpreter the sandbox prepares has it")
    if launcher == "{python}" and (x.d / script).is_file():
        missing = sf.common.missing_under_tool_python(x.d / script)
        if missing:
            raise Refused("this analysis is not run: " + sf.common.tool_python_words(script, missing))
    at_script = argv.index(script, 1)
    problems, named, taken = [], [], {}
    for word in argv:
        problems += text_problems(word, sa, f"the word `{word}`")
    for i, word in enumerate(argv[at_script + 1:], at_script + 1):
        why_not, files = word_problems(x, word)
        problems += why_not
        named += [(i, c, f) for c, f in files]
    also = [str(w) for w in getattr(a, "also_reads", None) or []]
    for w in also:
        if not (x.d / w).is_file() or set(w) & PATTERN or w.startswith("~"):
            problems.append(f"`--also-reads {w}` does not name one existing file (paths are read from the exploratory study directory)")
    files = {script: x.d / script, **{c: f for _i, c, f in named}, **{w: x.d / w for w in also if (x.d / w).is_file()}}
    for tok, f in files.items():
        problems += file_problems(f, sa, tok)
    not_a_date = [{"file": tok, "line": n} for tok, f in files.items() if f.suffix.lower() not in (".json", ".parquet")
                  for n in not_a_date_lines(f.read_text(errors="replace"))]  # each line an analysis's own file marks as not data
    for tok, f in files.items():  # the data an analysis is given; its own script, a Python file, may be a shared one from elsewhere
        if not (tok == script and script.endswith(".py")):
            problems += [q for q in [place_problem(x, tok, f)] if q]
    problems += cut_off_problems(x, sa, files)
    if problems:
        x.add(a.by, "analysis.refused", {"argv": argv, "why": a.why, "refused_because": problems})
        raise Refused("this analysis names what was held out, or names it in a way the tool cannot confine, so it is not run "
                      "(the refusal is logged): " + "; ".join(problems[:4]))
    # what goes into the scratch folder, and the command as it runs there: a file from outside the exploratory study is
    # given to the script under `outside/`, and the word that named it is rewritten to say so
    placed, argv_as_run = [], list(argv)

    def give(word: str, f: Path, role: str, prefix: str = "") -> str:
        at = place(x, f, taken, prefix)
        placed.append({"word": word, "from": os.path.relpath(f, x.d), "at": at, "sha256": sf.sha_file(f), "bytes": f.stat().st_size, "role": role})
        return at

    argv_as_run[at_script] = give(script, x.d / script, "script")
    for n, (i, c, f) in enumerate(named, 1):
        at = give(c, f, "named", f"{n:02d}-")
        if at != Path(os.path.normpath(c)).as_posix():
            argv_as_run[i] = argv_as_run[i][:len(argv_as_run[i]) - len(c)] + at
    for w in also:
        give(w, x.d / w, "also-reads")
    n = count(ev, "analysis.run") + 1
    lid = f"A-{n:03d}"
    out_rel, err_rel = f"output-records/{lid}.out.txt", f"output-records/{lid}.err.txt"
    page = f"figures/{Path(script).stem}-{lid}{PAGE}" if export else None
    then = None
    if page:  # the notebook's page, exported after the run in the same folder and sandbox: it holds only what this analysis had
        then = ["-m", "marimo", "-q", "-y", "export", "html", argv_as_run[at_script], "-o", page, "--no-sandbox", "-f",
                *(["--", *argv_as_run[at_script + 1:]] if argv_as_run[at_script + 1:] else [])]
    ran = run_in_scratch(x, sa, argv_as_run, argv[:at_script], placed, then=then)
    try:
        code, out, err = ran["code"], ran["out"], ran["err"]
        crossing, wrote, not_kept = [], {}, []
        crossing += text_problems(out, sa, "what the analysis printed") + text_problems(err, sa, "what the analysis wrote to standard error")
        exported = ran.get("then")
        if exported:
            crossing += text_problems(exported["out"] or "", sa, "what the export printed") + text_problems(exported["err"] or "", sa, "what the export wrote to standard error")
        withheld = bool(crossing)  # held-out data that came back in the output is not kept and is not shown to whoever ran the analysis
        if ran["log_changed"]:
            crossing.append("the exploratory study log was changed while the analysis ran, and the tool put it back as it stood: an analysis does not call the tools")
        wrong = sandbox.judged(ran, "the analysis")
        if wrong["left_alive"]:
            crossing.append(wrong["left_alive"])
        if wrong["tools_changed"]:
            crossing.append(wrong["tools_changed"] + ": look at those files before any tool of this package is run again")
        if ran["meddled"]:
            crossing.append("the analysis changed files in the exploratory study itself, outside its scratch folder ("
                            + ", ".join(ran["meddled"][:5]) + "): an analysis writes only into its own folder. A file it added was "
                            "taken out again; a file it changed or removed could not be put back")
        for rel, q in sorted(ran["new"].items()):
            if kept_place(rel):
                not_kept.append({"file": rel, "why": "an analysis leaves nothing in a place the tool or another role keeps"})
                continue
            if MARIMO_CACHE in Path(rel).parts:
                not_kept.append({"file": rel, "why": "marimo's cache of a notebook's outputs: the outputs are in the output record and the page"})
                continue
            crossed = file_problems(q, sa, rel, figure=rel.startswith("figures/"), written=True)
            if crossed:
                crossing += crossed
                not_kept.append({"file": rel, "why": "it crosses the sandbox"})
                continue
            wrote[rel] = sf.sha_file(q)
            (x.d / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(q, x.d / rel)
        not_kept += [{"file": rel, "why": "a link, or not a plain file"} for rel in ran["odd"]]
        not_kept += [{"file": rel, "why": "a file the analysis was given, changed in the scratch folder; the original is untouched"} for rel in ran["changed"]]
    finally:
        shutil.rmtree(ran["scratch"], ignore_errors=True)
    if withheld:
        out = err = "[withheld by the tool: what the analysis printed crosses the sandbox, so it is neither kept nor shown]\n"
    (x.d / out_rel).write_text(f"[{WAY}: output of {lid}]\n" + out)
    if err.strip():
        (x.d / err_rel).write_text(f"[{WAY}: standard error of {lid}; not part of the output a recheck compares]\n" + err)
    figures = [{"file": rel, "sha256": sha_, "bytes": (x.d / rel).stat().st_size} for rel, sha_ in sorted(wrote.items())
               if rel.startswith("figures/") and Path(rel).suffix.lower() in FIGURES]
    if page and page in wrote:  # the notebook's page: a figure a person opens in a browser
        figures.append({"file": page, "sha256": wrote[page], "bytes": (x.d / page).stat().st_size, "page": SECOND_RUN, "quotable": False})
    crossing += [f"held-out data appeared at {p}" for p in held_out_present(sa)]
    inputs = [{"word": f["word"], "sha256": f["sha256"], "bytes": f["bytes"]} for f in placed if f["role"] != "script"]
    parquet_read = {f["word"]: {**parquet_in_words(Path(os.path.normpath(x.d / f["from"]))), "given_to_the_analysis": f.get("given")} for f in placed
                    if f["role"] != "script" and stac_tool().is_parquet(Path(os.path.normpath(x.d / f["from"])))}
    declared = sum(int(n) for n in COMPARISONS.findall(out))
    how = {"folder": "a scratch folder that held the files below and nothing else", "confined": ran["confined"], "placed": placed,
           "argv_as_run": argv_as_run, "not_kept": not_kept, "processes_ended": ran["ended"],
           "sandbox": ran["sandbox"], "interpreter": ran["interpreter"], "environment": ran["environment"],
           "launcher_settings": ran["settings"], "interpreter_file": ran.get("interpreter_file")}
    if parquet_read:
        how["parquet_read_by_the_sandbox"] = parquet_read
    if notebook:
        how["notebook"] = {"kind": "marimo", "run_as": "a script, top to bottom in the order its cells depend on each other (python NOTEBOOK)",
                           "numbers": "only what the notebook printed is the analysis's output; what a cell shows without printing is not"}
        if page:
            how["notebook"]["page"] = ({"file": page, "sha256": wrote[page], "exported": SECOND_RUN, "quotable": False} if page in wrote
                                       else {"file": None, "not_exported": (f"the export ended {exported['code']}: " + (exported.get("why_not") or (exported["err"] or "").strip()[-300:]))
                                             if exported else "the analysis did not end well, so its page was not exported"})
    output_record = {"id": lid, "why": a.why, "argv": argv, "launcher": launcher, "script": {"word": script, "sha256": placed[0]["sha256"]},
               "inputs": inputs, "exit_code": code, "output": {"file": out_rel, "sha256": sf.sha_file(x.d / out_rel)},
               "standard_error": {"file": err_rel, "sha256": sf.sha_file(x.d / err_rel)} if err.strip() else None,
               "figures": figures, "comparisons_declared": declared, "wrote": wrote, "ran_in": how, "at": sf.now(), "by": a.by}
    sha = write_json(x.d / f"output-records/{lid}.json", output_record)
    x.add(a.by, "analysis.run", {"id": lid, "why": a.why, "argv": argv, "script_sha": output_record["script"]["sha256"], "inputs": inputs,
                             "exit_code": code, "output_sha": output_record["output"]["sha256"], "output_record_sha": sha,
                             "streams": "separate", "err_sha": output_record["standard_error"]["sha256"] if err.strip() else None,
                             "figures": figures, "comparisons_declared": declared,
                             "wrote": wrote, "ran_in": how, "out_head": out[:1500], **({"not_a_date": not_a_date} if not_a_date else {})})
    if crossing:
        x.add(a.by, "held-out.reached", {"analysis": lid, "what": crossing})
    print(out, end="" if out.endswith("\n") or not out else "\n")
    if err.strip():
        print(err, end="" if err.endswith("\n") else "\n", file=sys.stderr)
    print(f"[{lid} logged ({WAY}), exit {code}, {len(inputs)} file(s) named, output in {out_rel}"
          + (f", {len(figures)} figure(s): {', '.join(f_['file'] for f_ in figures)}" if figures else "")
          + ("; the script could open only the system's folders, its interpreter and its own scratch folder" if ran["confined"] == CONFINED_BY_THE_KERNEL
             else "; NOT confined by the kernel on this machine: the script ran in a scratch folder, and a path it built itself was not stopped ("
                  + str(ran["sandbox"].get("why_not")) + ")")
          + (f"; {len(not_kept)} file(s) it wrote were not kept" if not_kept else "")
          + (f"; {ran['ended']} process(es) it left running were ended" if ran["ended"] else "") + "]")
    if crossing:
        raise Refused(f"{lid} reached the held-out data ({crossing[0]}), past the hold-out guard. The exploratory study is spoiled: no preliminary result and "
                      "no hand-over can come from it, and the data it held out is no longer held out for this subject")


def run_variant(x: Exploration, sa: dict, d: dict, output_record: dict, variant: str) -> None:
    """A reviewer's variant of a logged analysis: its own script in the analysis's place, in the same scratch folder with the same
    files by checksum and the same sandbox, logged nowhere. The reviewer lists each one in the review with what it showed."""
    how_run = d.get("ran_in")
    if not how_run:
        raise Refused(f"{d['id']} was logged before analyses ran in a scratch folder: a variant runs only in an analysis's scratch folder")
    f = Path(os.path.normpath(x.d / variant))
    if not (f.is_file() and not f.is_symlink() and f.suffix == ".py" and f.parent == x.d / "review"):
        raise Refused("`--variant` is a Python script the reviewer wrote in the exploratory study's review/ folder")
    problems = text_problems(f.read_text(errors="replace"), sa, f"the variant `{variant}`")
    problems += cut_off_problems(x, sa, {variant: f})
    for g in how_run["placed"]:
        if g["role"] != "script" and sf.sha_file(Path(os.path.normpath(x.d / g["from"]))) != g["sha256"]:
            problems.append(f"`{g['from']}` is not the file {d['id']} was given")
    if problems:
        raise Refused("the variant is not run: " + "; ".join(problems[:4]))
    placed = [dict(g, **{"from": os.path.relpath(f, x.d), "sha256": sf.sha_file(f)}) if g["role"] == "script" else g for g in how_run["placed"]]
    at_script = d["argv"].index(output_record["script"]["word"], 1)
    ran = run_in_scratch(x, sa, how_run["argv_as_run"], d["argv"][:at_script], placed)
    shutil.rmtree(ran["scratch"], ignore_errors=True)
    if ran["log_changed"] or ran["meddled"]:
        raise Refused("the variant changed the exploratory study while it ran: a script writes only into its own scratch folder")
    crossing = text_problems(ran["out"], sa, "what the variant printed") + text_problems(ran["err"], sa, "what the variant wrote to standard error")
    if crossing:
        raise Refused("what the variant printed crosses the sandbox, so it is not shown: " + crossing[0])
    print(ran["out"], end="" if ran["out"].endswith("\n") else "\n")
    print(f"[a variant of {d['id']} ({WAY}), run by the reviewer in the analysis's scratch folder with the same {len(placed) - 1} file(s) by "
          f"checksum: exit {ran['code']}. It is not logged and changes nothing in the exploratory study: list it in your review, with what it showed]")


def cmd_recheck(x: Exploration, a) -> None:
    """Run a logged analysis again and compare what comes out, without adding an analysis: for the review agent. With
    `--variant`, run the reviewer's own script in the analysis's place instead, unlogged."""
    ev = x.events()
    sa = held_out_located(x.started()["data"]["held_out"], x)
    e = next((e for e in ev if e["kind"] == "analysis.run" and e["data"]["id"] == a.analysis), None)
    if e is None:
        raise Refused(f"there is no {a.analysis} in the log")
    d = e["data"]
    output_record = json.loads((x.d / f"output-records/{d['id']}.json").read_text())
    if getattr(a, "variant", None):
        if held_out_present(sa):
            raise Refused("held-out data is in the workspace; nothing is run")
        return run_variant(x, sa, d, output_record, a.variant)
    how_run = d.get("ran_in")
    if not how_run:  # A5-11: an analysis an older tool logged, before analyses ran in a scratch folder, is not run again any other way
        raise Refused(f"{d['id']} was logged before analyses ran in a scratch folder (by an older tool): a recheck runs an analysis only in its "
                      "scratch folder, built again from the same files, so nothing is run")
    script = x.d / output_record["script"]["word"]
    if sf.sha_file(script) != d["script_sha"]:
        raise Refused(f"the script of {d['id']} is not the script that was logged; nothing is run")
    for i in d["inputs"]:
        if sf.sha_file(x.d / i["word"]) != i["sha256"]:
            raise Refused(f"`{i['word']}` is not the file {d['id']} read; nothing is run")
    if held_out_present(sa):
        raise Refused("held-out data is in the workspace; nothing is run")
    late = cut_off_problems(x, sa, {f["from"]: Path(os.path.normpath(x.d / f["from"])) for f in how_run.get("placed") or []}
                            or {i["word"]: x.d / i["word"] for i in d["inputs"]})
    if late:
        raise Refused("nothing is run: " + "; ".join(late[:3]))
    head = f"[{WAY}: output of {d['id']}]\n"
    for f in how_run["placed"]:  # the same scratch folder is built again from the same files, by checksum
        if sf.sha_file(Path(os.path.normpath(x.d / f["from"]))) != f["sha256"]:
            raise Refused(f"`{f['from']}` is not the file {d['id']} was given; nothing is run")
    at_script = d["argv"].index(output_record["script"]["word"], 1)
    ran = run_in_scratch(x, sa, how_run["argv_as_run"], d["argv"][:at_script], how_run["placed"])
    shutil.rmtree(ran["scratch"], ignore_errors=True)
    if ran["log_changed"] or ran["meddled"]:
        raise Refused(f"the script of {d['id']} changed the exploratory study while it was run again ("
                      + ", ".join((["the log, which the tool put back"] if ran["log_changed"] else []) + ran["meddled"][:5])
                      + "): an analysis writes only into its own scratch folder")
    code, out = ran["code"], ran["out"]
    pinned = (f"it ran in a scratch folder holding the {len(how_run['placed'])} file(s) the analysis was given, each the same by checksum, "
              + ("and the kernel kept it from opening anything else but the system's folders"
                 if ran["confined"] == CONFINED_BY_THE_KERNEL else
                 "but this machine has no kernel sandbox, so a file the script opens by a path it builds itself is not pinned"))
    same = sf.sha_text(head + out) == d["output_sha"] and code == d["exit_code"]
    print(out, end="" if out.endswith("\n") else "\n")
    print(f"[recheck of {d['id']} ({WAY}): exit {code}; " + ("the output is identical to what was logged" if same else
                                                            "THE OUTPUT DIFFERS from what was logged") + f"; {pinned}]")
    if not same:
        raise Refused(f"{d['id']} does not reproduce: run again, the same script on the same files gives another output")


def cmd_choice(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    alts = [s.strip() for s in a.alternative or [] if s.strip()]
    if not alts:
        raise Refused("a choice has at least one alternative (`--alternative`, repeatable): what else could have been done")
    if a.analysis and not any(e["kind"] == "analysis.run" and e["data"]["id"] == a.analysis for e in ev):
        raise Refused(f"there is no {a.analysis} in the log")
    cid = f"CHOICE-{count(ev, 'choice.recorded') + 1:03d}"
    analyses = [e["data"]["id"] for e in ev if e["kind"] == "analysis.run"]
    x.add(a.by, "choice.recorded", {"id": cid, "choice": a.choice, "alternatives": alts, "rests_on": a.rests_on, "analysis": a.analysis,
                                    "after_analyses": len(analyses), "after": analyses[-1] if analyses else None})
    print(f"{cid} recorded ({WAY}): {a.choice}\n"
          + (f"[written down after {analyses[-1]}: {len(analyses)} {'analysis' if len(analyses) == 1 else 'analyses'} had run, and the preliminary result will say so]" if analyses
             else "[written down before any analysis, and the preliminary result will say so]"))


def cmd_note(x: Exploration, a) -> None:
    """A note raised while exploring: what it says was seen while exploring and is not a tested claim."""
    x.started()
    note = sf.raise_note(x, x.events(), a, x.add, write_json,
                         {"from": "an exploratory study: what it says was seen while exploring and is not a tested claim"})
    print(f"note {note['id']} recorded ({WAY}; {a.kind}: {a.about})")


_part("preliminary_result")  # tools/parts/explore/preliminary_result.py: the preliminary result: its numbers checked against the analyses, its words, and a correction


def cmd_review(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    if a.verdict not in VERDICTS:
        raise Refused(f"the verdict is one of {VERDICTS}")
    if not last(ev, "preliminary-result.recorded") and not last(ev, "exploration.ended"):
        raise Refused("there is nothing to review yet: no preliminary result is recorded and the exploratory study has not ended")
    if a.by.casefold() in did_the_work(ev):
        raise Refused(f"{a.by} did part of this exploratory study; the review is by an agent that did none of it")
    target = last(ev, "preliminary-result.recorded") or last(ev, "exploration.ended")
    named = reviewers(ev, target["seq"])
    if a.by.casefold() not in named:
        raise Refused(f"{a.by} was not named as a reviewer of this exploratory study before "
                      + (f"preliminary result version {target['data']['version']} was recorded" if target["kind"] == "preliminary-result.recorded" else "it ended")
                      + ". A review comes from a reviewer the coordinating step named in the log beforehand (`explore.py reviewer`), "
                      "never from a name first typed at the review"
                      + (f". Named in time: {', '.join(sorted(named))}" if named else ""))
    if named[a.by.casefold()].casefold() in did_the_work(ev):
        raise Refused(f"{a.by} was named as a reviewer by {named[a.by.casefold()]}, who did part of this exploratory study; a reviewer "
                      "is named by someone who did none of it")
    src = Path(a.file).resolve()
    if not src.is_file():
        raise Refused(f"the review file {a.file} does not exist")
    on_file = preliminary_result_on_file(ev)
    if on_file:  # the verdict is for the words the reviewer read, not for whatever stands when the command arrives
        read = str(getattr(a, "read_preliminary_result", None) or "").strip().lower()
        if not read:
            raise Refused("`--read-preliminary-result` gives the sha256 of the preliminary-result.json you read (`status` prints it as `preliminary_result_json_sha256`): a "
                          "review is recorded for the words the reviewer read")
        if read != on_file["data"]["json_sha"]:
            raise Refused(f"the preliminary result on file (preliminary-result.json, sha256 {on_file['data']['json_sha']}) is not the one you read (sha256 {read}): it "
                          "was revised or its wording corrected since. Read the preliminary result as it stands and review that")
    points, problem = common.review_points(src.read_text(errors="replace"))
    if problem:
        raise Refused(problem + ". Nothing was recorded")
    bias = sf.bias_review_problem(ev, src.read_text(errors="replace"))  # factory version 0.55.0: a review of the scientist's own claim
    if bias:
        raise Refused(bias + ". Nothing was recorded")
    changes = [p["n"] for p in points if p["weight"] == common.CHANGES]
    if a.verdict == "holes-found" and not changes:
        raise Refused("the verdict holes-found is given only when at least one point is major, and every point here is "
                      "minor, putting a number or a word in order: record it as no-holes-found, with its minor points listed. The analyst may take a "
                      "minor point without a new version (`explore.py correct --minor REVIEW-NNN:POINT`). Nothing was recorded")
    if a.verdict == "no-holes-found" and changes:
        raise Refused(f"point(s) {', '.join(map(str, changes))} change the conclusion, so the verdict is holes-found. Nothing was recorded")
    n = count(ev, "review.verdict") + 1
    dest = x.d / "verdicts" / f"REVIEW-{n:03d}.md"
    if src != dest:
        shutil.copyfile(src, dest)
    preliminary_result = last(ev, "preliminary-result.recorded")
    x.add(a.by, "review.verdict", {"n": n, "verdict": a.verdict, "file": f"verdicts/{dest.name}", "sha": sf.sha_file(dest),
                                   "of_preliminary_result_version": preliminary_result["data"]["version"] if preliminary_result else None,
                                   "of_preliminary_result_json_sha": preliminary_result_on_file(ev)["data"]["json_sha"] if preliminary_result else None,
                                   "corrections_seen": sum(1 for e in ev if preliminary_result and e["kind"] == "preliminary-result.corrected" and e["seq"] > preliminary_result["seq"]),
                                   "points": points})
    minor = len(points) - len(changes)
    print(f"review {n} recorded ({WAY}): {a.verdict}; {len(changes)} major point(s), which could change the conclusion, and {minor} minor. "
          + ("Next: the analyst revises the preliminary result (a new version, reviewed again) or ends the exploratory study as a note or a stop, "
             "unless the scientist ends the review rounds (`told-the-agent --about end-reviews`)" if changes else
             "Next: the decision" + (f"; the analyst may take the minor points first (`correct --minor REVIEW-{n:03d}:POINT`), which "
                                     "keeps this review standing" if minor else "")))
    for line in sf.flags_in_words([f for f in preliminary_result_overclaiming(x, x.events()) if f["what"] == f"verdicts/{dest.name}"]):
        print(f"overclaiming check (a warning, not a refusal): {line}")


def cmd_reviewer(x: Exploration, a) -> None:
    """Name who will review this exploratory study. It is done by whoever coordinates the work, before a preliminary result exists."""
    ev = x.events()
    x.started()
    x.check_actor(a.by)
    x.check_actor(a.reviewer)
    worked = did_the_work(ev)
    if a.by.casefold() in worked:
        raise Refused(f"{a.by} did part of this exploratory study; the reviewer is named by the coordinating step, which did none of it")
    if a.reviewer.casefold() in worked:
        raise Refused(f"{a.reviewer} did part of this exploratory study; a reviewer did none of it")
    if a.reviewer.casefold() == a.by.casefold():
        raise Refused("whoever names the reviewer is not the reviewer")
    if a.reviewer.casefold() in reviewers(ev, len(ev)):
        raise Refused(f"{a.reviewer} is already named as a reviewer of this exploratory study")
    x.add(a.by, "reviewer.named", {"reviewer": a.reviewer})
    preliminary_result = last(ev, "preliminary-result.recorded")
    print(f"reviewer named ({WAY}): {a.reviewer}"
          + (f". Preliminary result version {preliminary_result['data']['version']} was recorded before this, so {a.reviewer} can review the next version, not that one"
             if preliminary_result else ". A review of any preliminary result recorded from now on is taken from this name"))


_part("decision")  # tools/parts/explore/decision.py: the person's decision on a reviewed preliminary result: the question, the answer, its standing


def cmd_end(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    if a.outcome not in OUTCOMES:
        raise Refused(f"an exploratory study ends as one of {OUTCOMES}")
    if a.outcome == "preliminary-result-noted":
        raise Refused("an exploratory study ends as a preliminary result noted when a person says the reviewed preliminary result is not worth testing (`decision --answer "
                      "not-worth-testing`), and that ends it; no agent ends one so")
    data = {"outcome": a.outcome, "summary": a.summary}
    if a.outcome == "preliminary-result":
        if breached(ev):
            raise Refused("this exploratory study is spoiled; it can end as a stop, not as a preliminary result")
        if not last(ev, "preliminary-result.recorded"):
            raise Refused("no preliminary result is recorded; record it with `preliminary result`, or end as a note, a method or a stop")
        if not reviewed(ev):
            raise Refused("the latest preliminary result has not been reviewed: an exploratory study ends as a preliminary result only after a review agent "
                          "has looked at the preliminary result it ends on. Hand it back for review; `end` comes after the review is answered")
        if not review_stands(ev):
            raise Refused("the preliminary result was corrected after it was reviewed: the review covers the words the reviewer saw, not the "
                          "words that stand now. Hand it back for review; `end` comes after the corrected preliminary result has been reviewed")
        wanting = decision_problems(ev)
        if wanting:
            raise Refused("an exploratory study ends as a preliminary result once a person has said the reviewed preliminary result is worth testing: "
                          + wanting[0] + ". Results that are technically right are often unremarkable until somebody who knows the "
                          "field says why they matter; the coordinating agent asks the person (the question can be drafted with `ask-decision`)")
    if a.outcome == "note" and not count(ev, "note.raised"):
        raise Refused("no note is recorded; record it with `note`")
    if a.outcome == "method":
        f = (x.d / (a.file or "")).resolve()
        if not a.file or not f.is_file() or not f.is_relative_to(x.d):
            raise Refused("ending as a method names the method's script inside the exploratory study (`--file`)")
        data["method"] = {"file": os.path.relpath(f, x.d), "sha256": sf.sha_file(f)}
    if not str(a.summary or "").strip():
        raise Refused("`--summary` says in a sentence what the exploratory study came to")
    x.add(a.by, "exploration.ended", data)
    print(f"ended ({WAY}) as a {a.outcome}." + (" Next: `hand-over`, by the coordinating agent." if a.outcome == "preliminary-result" else ""))


def handover_problems(x: Exploration, ev: list) -> list:
    start, p = ev[0], []
    sa = held_out_located(start["data"]["held_out"], x)
    ended, preliminary_result = last(ev, "exploration.ended"), last(ev, "preliminary-result.recorded")
    if sa["how"] == "nothing":
        p.append("nothing was held out, so there is no data a confirmatory study could hold out")
    if breached(ev):
        p.append("held-out data reached this exploratory study, so it is no longer held out")
    if not ended or ended["data"]["outcome"] != "preliminary-result":
        p.append("the exploratory study has not ended as a preliminary result")
    if preliminary_result:
        verdicts = [e for e in ev if e["kind"] == "review.verdict" and e["seq"] > preliminary_result["seq"]]
        if not verdicts:
            p.append("no review agent has looked at the latest preliminary result")
        elif not review_stands(ev):
            p.append("the preliminary result was corrected after its latest review, so no review covers the preliminary result as it stands")
        for name, key in (("preliminary-result.json", "json_sha"), ("preliminary-result.md", "md_sha")):
            if sf.sha_file(x.d / name) != preliminary_result_on_file(ev)["data"][key]:
                p.append(f"{name} is not the preliminary result that was recorded")
        p += decision_problems(ev)
    mark = f"{start['seq']}:{start['hash']}"
    lines = [ln for ln in record_lines(x.record()) if ln.get("started") == mark]
    if not any(ln.get("kind") == "explored" for ln in lines) or (sa["how"] != "nothing" and not any(ln.get("kind") == "held-out" for ln in lines)):
        p.append(f"the record ({start['data']['record']['path_from_exploration']}) no longer holds this exploratory study's lines")
    here = held_out_present(sa)
    if here:
        p.append(f"held-out data is in the workspace ({here[0]})")
    return p


def cmd_hand_over(x: Exploration, a) -> None:
    ev = x.events()
    start = x.started()
    problems = handover_problems(x, ev)
    if problems:
        raise Refused("nothing is handed over: " + "; ".join(problems))
    if a.by.casefold() in did_the_work(ev):
        raise Refused(f"{a.by} did the exploring; the hand-over is made by the coordinating agent, which did not")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", a.study_id or "") or a.study_id == x.d.name:
        raise Refused("`--study-id` names the confirmatory study (for example STUDY-0002); it is not the exploratory study's name")
    said = decision_now(ev)
    standing = decision_standing(ev, said)
    if standing == sf.PRACTICE and not practice_decision(a):
        raise Refused("the person's decision on this preliminary result was typed at a command line (practice). A hand-over from a practice decision "
                      "says so: add `--local-practice`, and the registration request will show it")
    preliminary_result = json.loads((x.d / "preliminary-result.json").read_text())
    sa, stub = start["data"]["held_out"], preliminary_result["proposed_plan"]
    verdict = [e for e in ev if e["kind"] == "review.verdict"][-1]
    out = x.d / "hand-over"
    out.mkdir(exist_ok=True)
    w = sa.get("window")
    request = (x.d / "request.md").read_text().rstrip() + "\n\n---\n\n" + "\n".join([
        f"## From {start['data']['id']} (exploring, not a finding)", "",
        f"This request was first explored. The exploratory study ended in a preliminary result, version {preliminary_result['version']}, which is {PRELIMINARY_RESULT_STATUS_WORDS}.", "",
        *([estimate_line(preliminary_result), ""] if preliminary_result.get("estimate") else []),
        f"**The preliminary result.** {preliminary_result['what_seems_true'].strip()}", "",
        f"**How it was found.** {preliminary_result['how_it_was_found'].strip()} {preliminary_result['tried']['analyses']} analyses were run, "
        f"{preliminary_result['tried']['failed']} failed, {preliminary_result['tried']['refused']} {'was' if preliminary_result['tried']['refused'] == 1 else 'were'} refused at the hold-out guard."
        + (f" {preliminary_result['sandboxed']['in_a_scratch_folder_only']} of the analyses ran in a scratch folder only, with no kernel sandbox."
           if (preliminary_result.get("sandboxed") or {}).get("in_a_scratch_folder_only") else "")
, "",
        f"**The question proposed for the confirmatory study.** {stub['question']}", "",
        "**What is published, as the preliminary result cites it.**", "", *common.published_lines(preliminary_result.get("published")), "",
        f"**The difference that matters, as proposed.** {stub['difference_that_matters']}", "",
        "**Already looked at (working data from now on).** " + str(sa["working"].get("description") or "see the exploratory study log") + "", "",
        *([f"**The held-out data, as proposed.** {sa['held_out_data']['kind_in_words'].capitalize()}, proposed by {sa['held_out_data']['proposed_by']} "
           f"at {sa['held_out_data']['proposed_at']} from metadata only; the proposal is `hand-over/held-out-data.yaml`, and the request to register the plan shows it in words.", ""]
          if sa.get("held_out_data") else []),
        "**Held out.** Only what the exploratory study held out: " + (f"{w['start']} to {'onward' if w.get('open_ended') else w['end']}" if w
                                                               else ", ".join(sa.get("sites") or sa.get("releases") or []))
        + (f", after the cut-off {sa['cut_off']}; the study takes the cut-off and the working data's checksums from this exploratory study's "
           "start" if sa.get("cut_off") else "") + f". {sa.get('why')}", "",
        f"**The review of the preliminary result.** {verdict['data']['verdict']} ({verdict['data']['file']} in the exploratory study), recorded "
        f"under the name {verdict['actor']}"
        + (f", who was named as a reviewer by {reviewers(ev, len(ev)).get(verdict['actor'].casefold())} before the preliminary result was recorded"
           if verdict["actor"].casefold() in reviewers(ev, len(ev)) else "")
        + (lambda before, since: (f". The preliminary result's wording was corrected {before} time(s) before that review" if before else "")
           + (f"{'' if before else '. The preliminary result was corrected'}{', and' if before else ''} {since} time(s) since, each taking a minor point that review named"
              if since else (", and not since" if before else "")))(
            sum(1 for c in preliminary_result.get("corrections") or [] if not c.get("minor")), sum(1 for c in preliminary_result.get("corrections") or [] if c.get("minor")))
        + f"; the exploring was done under {', '.join(sorted({e['actor'] for e in ev if e['kind'] in ('analysis.run', 'preliminary-result.recorded')}))}. "
        "Names are typed, not proven: whether the reviewer was a separate agent with a fresh context is in the run's record, not in this line.", "",
        *([f"**The review rounds, ended by the scientist.** Told the agent by {rounds_ended(ev)['data']['told_by']}: \"{rounds_ended(ev)['data']['in_words']}\". "
             "Points of the last review left open: " + " ".join(common.points_in_words(rounds_ended(ev)['data']['open_points'])), ""] if rounds_ended(ev) else []),
        *([f"**Minor points of the last review not taken.** " + " ".join(common.points_in_words([q for q in open_points(ev) if q['weight'] == common.MINOR])), ""]
          if [q for q in open_points(ev) if q["weight"] == common.MINOR] else []),
        f"**Is it worth testing?** {decision_in_words(ev, said)}" + ({TOLD: " (the person's word to the agent: it starts the plan, and "
                                                             "registering the plan is still the person's approval)",
                                                             sf.PRACTICE: " (handed over in practice: the answer was typed)"}.get(
            standing, " (an answer an older log holds, read as the steer it was)")) + ".", "",
        f"**The fit note.** {' '.join(sf.fit_in_words(last(ev, 'fit.noted'))[:2])}", "",
        "## What you told the agent", "",
        *([f"- *{q}* {t}" for q, t in told_in_words(ev)] or ["Nothing besides whether it is worth testing: no judgement call was put to the scientist, and the "
                                                             "review rounds were not ended by them."]), "",
        "The preliminary result's checksum and the exploratory study log's fingerprint are in `hand-over/hand-over.json`.", ""])
    (out / "request.md").write_text(request)
    held = {"pair": sa["subject"], "why_this_window": sa.get("why")}
    fd = sa.get("held_out_data")
    if fd:  # the proposal and its seed travel with the hand-over, byte for byte, so the plan can name them and the registration show them
        src = Path(fd["file"])
        if sf.sha_file(src) != fd["sha256"]:
            raise Refused(f"the proposal of the held-out data this exploratory study held out ({src}) is missing or changed since the start")
        shutil.copyfile(src, out / "held-out-data.yaml")
        if held_out_tool().seed_path(src).is_file():
            shutil.copyfile(held_out_tool().seed_path(src), out / "held-out-data.seed")
        held["held_out_data"] = os.path.relpath(out / "held-out-data.yaml", x.record().parent / a.study_id)
    if w:
        held["window"] = {"start": w["start"], "end": "CHOOSE: a date inside the held-out window" if w.get("open_ended") else w["end"]}
    if sa.get("cut_off"):  # the release: its window starts the day after the cut-off
        held["window"] = {"start": (dt.date.fromisoformat(sa["cut_off"]) + dt.timedelta(days=1)).isoformat(),
                          "end": "CHOOSE: the last day of the last period the plan needs"}
    plan_stub = {"study": a.study_id, "question": stub["question"], "quantity_estimated": stub["quantity_estimated"],
                 "data": {"working": a_sentence(sa["working"].get("description") or "the working data") + " Explored in " + start["data"]["id"]
                          + ": already seen, never held out.", "held_out": held},
                 "from_the_preliminary_result": {k: v for k, v in stub.items() if k not in ("question", "quantity_estimated")},
                 "choices_to_fix_in_the_plan": [f"{c['choice']}: {c['how']}" for c in preliminary_result["choices_that_would_change_it"]],
                 "pitfalls_to_make_hard_cases": preliminary_result["pitfalls"],
                 "what_you_told_the_agent": [{"question": q, "answer": t} for q, t in told_in_words(ev)],
                 **({"model_may_already_know": last(ev, "fit.noted")["data"]["model_may_already_know"]}
                    if (last(ev, "fit.noted") or {}).get("data", {}).get("model_may_already_know") else {}),
                 **({"published": preliminary_result["published"]} if preliminary_result.get("published") else {})}
    (out / "analysis-plan.stub.yaml").write_text(
        f"# Exploring: a stub from {start['data']['id']}, not an analysis plan. The study tool will not read this file.\n"
        "# The analyst writes analysis-plan.yaml from factory/templates/analysis-plan.yaml at the plan stage and takes\n"
        "# from here the question, the quantity, the data and the choices to fix. The held-out data may only be what the\n"
        "# exploratory study held out; `explore.py check-study` refuses anything else.\n"
        + yaml.safe_dump(plan_stub, sort_keys=False, allow_unicode=True, width=110))
    study_dir = os.path.relpath(x.record().parent / a.study_id, x.d)
    command = ["uv", "run", "tools/sf.py", "start", "--study", f"<the exploratory study>/{study_dir}", "--id", a.study_id,
               "--question", stub["question"], "--request", "<the exploratory study>/hand-over/request.md", "--by", "agent:<the coordinating agent>", "--model", "<the model it runs as>"]
    figs = []
    (out / "figures").mkdir(exist_ok=True)
    for e in ev:  # every figure an analysis kept, by checksum, with the analysis's own reason as its caption: the registration shows them all
        if e["kind"] == "analysis.run":
            for fig in e["data"].get("figures") or []:
                src_fig = x.d / fig["file"]
                if sf.sha_file(src_fig) != fig["sha256"]:
                    raise Refused(f"the figure {fig['file']} of {e['data']['id']} is not the picture the analysis kept; nothing is handed over")
                name = f"{e['data']['id']}-{Path(fig['file']).name}"
                shutil.copyfile(src_fig, out / "figures" / name)
                figs.append({"file": f"figures/{name}", "sha256": fig["sha256"], "analysis": e["data"]["id"],
                             "caption": " ".join(str(e["data"].get("why") or "").split())[:300]})
    write_json(out / "figures.json", {"kind": "the exploratory study's figures, for the registration", "figures": figs})
    sha = write_json(out / "hand-over.json", {
        "kind": "hand-over", "from": start["data"]["id"], "for": "sf.py start", "study_id": a.study_id,
        "study_directory_from_exploration": study_dir, "question": stub["question"],
        "request": {"file": "hand-over/request.md", "sha256": sf.sha_file(out / "request.md")},
        "plan_stub": {"file": "hand-over/analysis-plan.stub.yaml", "sha256": sf.sha_file(out / "analysis-plan.stub.yaml")},
        "preliminary-result": {"version": preliminary_result["version"], "sha256": sf.sha_file(x.d / "preliminary-result.json"), "status": PRELIMINARY_RESULT_STATUS},
        "review": verdict["data"], "decision": {"seq": said["seq"], "hash": said["hash"], "answer": said["data"]["answer"], "by": said["actor"],
                                              "standing_at_the_hand_over": standing,
                                              "practice": standing != sf.APPROVED_CHECKED,
                                              "note": "a standing shown here is what it was at the hand-over; the study asks the platform again"},
        "held_out": sa, "record": start["data"]["record"], "start_command": command,
        **({"own_claim": start["data"]["own_claim"]} if start["data"].get("own_claim") else {}),
        "then": "after the plan is written: explore.py check-study --exploration <this> --study <the study>"})
    x.add(a.by, "handed.over", {"study_id": a.study_id, "hand_over_sha": sha,
                                "request_sha": sf.sha_file(out / "request.md"), "study_directory_from_exploration": study_dir})
    print(f"handed over ({WAY}): hand-over/request.md, hand-over/analysis-plan.stub.yaml, hand-over/hand-over.json.\n"
          f"Start the study with:\n  uv run tools/sf.py start --study {study_dir} --id {a.study_id} --question \"{stub['question']}\" "
          "--request hand-over/request.md --by agent:<the coordinating agent> --model <the model it runs as>\n(paths from the exploratory study "
          "directory; `tools/` is the repository's, so run it from the repository's top with the paths made relative to it)")


def study_problems(x: Exploration, study_dir: Path) -> list:
    ev = x.events()
    start = x.started()
    sa, p = held_out_located(start["data"]["held_out"], x), []
    study = sf.Study(study_dir)
    sev = study.events()
    if not sev or sev[0]["kind"] != "study.started":
        return ["the study is not started"]
    over = last(ev, "handed.over")
    if not over:
        return ["this exploratory study was never handed over"]
    if (sf.request_of(sev) or {}).get("sha") != over["data"]["request_sha"]:
        p.append("the study was not started from this exploratory study's hand-over (its request is not hand-over/request.md)")
    if sa.get("cut_off"):  # the release the exploratory study held out, as its start bound it, is the one the study started with
        rel = sf.release_of(sev) or {}
        bound = sorted(b["sha256"] for b in sa.get("bound") or [])
        if rel.get("cut_off") != sa["cut_off"] or sorted(w["sha256"] for w in rel.get("working") or []) != bound:
            p.append(f"the exploratory study held out the release after {sa['cut_off']} and bound {len(bound)} working file(s) at its start, and "
                     "the study did not start with that cut-off and those files: start it from hand-over/request.md, which brings them")
    if sf.unblindings_path(study).resolve() != x.record().resolve():
        p.append(f"the study does not sit beside the record this exploratory study wrote to ({x.record()}), so the study tool "
                 "would not see what was explored")
    try:
        plan = study.plan()
    except Refused:
        return p + ["the study has no analysis plan yet: check it again when the plan is written"]
    held = (plan.get("data") or {}).get("held_out") or {}
    spec = (plan.get("tests") or {}).get("held-out") or {}
    pair = spec.get("pair") or held.get("pair")
    if not pair or sf.subject_key({}, {"pair": pair}) != subject_key(sa["subject"]):
        p.append("the plan's held-out subject (`pair`) is not the subject of this exploratory study, written the same way: the "
                 "record matches on it, so a different spelling would hide what was explored")
    window = sf.window_of(spec.get("window") or held.get("window"))
    working, aside = sa["working"].get("window"), sa.get("window")
    if aside:
        if window is None:
            p.append("the plan's held-out window is not two dates")
        elif not (aside["start"] <= window["start"] and window["end"] <= aside["end"]):
            p.append(f"the plan holds out {window['start']} to {window['end']}, which is not inside what the exploratory study held "
                     f"out ({aside['start']} to {'onward' if aside.get('open_ended') else aside['end']})")
    if working and (window is None or sf.windows_overlap(window, core(working))):
        p.append("the plan's held-out window touches the window that was explored: data that was used to explore cannot "
                 "be used to confirm what the exploring found")
    if sa.get("held_out_data"):
        named = held.get("held_out_data")
        if not named or sf.sha_file(study.d / str(named)) != sa["held_out_data"]["sha256"]:
            p.append("the exploratory study held out the held-out data a proposal named, and the plan's `data.held_out.held_out_data` does not name "
                     "that proposal, byte for byte (hand-over/held-out-data.yaml)")
    names = json.dumps(pair or {}).casefold() + " " + str(held.get("path") or "").casefold()
    if sa.get("sites") and not any(names_token(names, str(s), sa) for s in sa["sites"]):
        p.append(f"the plan's held-out subject names none of the sites that were held out ({', '.join(sa['sites'])})")
    if sa.get("releases") and not any(str(s).casefold() in names for s in sa["releases"]):
        p.append(f"the plan's held-out subject names none of the releases that were held out ({', '.join(sa['releases'])})")
    if pair and spec:
        try:
            for e in sf.earlier_unblindings(study, plan, spec, sev):
                p.append(f"the study tool's own record says this subject and window were already looked at by {e.get('study')} "
                         f"({e.get('test')}): the study would come out exploratory")
        except (KeyError, TypeError):
            pass
    finding = sf.attached_finding(sev) if hasattr(sf, "attached_finding") else None
    preliminary_result_shas = {e["data"][k] for e in ev if e["kind"] == "preliminary-result.recorded" for k in ("json_sha", "md_sha")}
    for e in sev:
        if e["kind"] == "finding.attached" or (finding is not None and e is finding):
            sha = e["data"].get("sha") or e["data"].get("sha256")
            f = study.d / str(e["data"].get("file") or e["data"].get("path") or "")
            text = f.read_text(errors="replace") if f.is_file() else ""
            if sha in preliminary_result_shas or PRELIMINARY_RESULT_STATUS in text or PRELIMINARY_RESULT_STATUS_WORDS in text or BANNER[:40] in text or OLD_BANNER in text:
                p.append("the finding attached to the study is the exploratory study's preliminary result: a preliminary result is never a finding")
    return p


def cmd_check_study(x: Exploration, a) -> None:
    problems = study_problems(x, Path(a.study))
    for q in problems:
        print("check-study:", q)
    if problems:
        raise Refused(f"{len(problems)} problem(s): the study does not hold out what this exploratory study held out")
    print("check-study: PASS. The study was started from the hand-over, its held-out data is inside what the exploratory study "
          "held out, and none of it was explored.")


def cmd_curation_list(x: Exploration, a) -> None:
    """The exploratory study's open notes for the curating agent (tools/parts/sf/shared.py), with the preliminary result they came beside."""
    ev = x.events()
    start = x.started()
    preliminary_result = last(ev, "preliminary-result.recorded")
    listed = sf.curation_notes(x, ev)
    sha = write_json(x.d / "curation-list.json", {
        "exploration": start["data"]["id"], "generated": sf.now(), **listed,
        "preliminary-result": {"file": "preliminary-result.json", "version": preliminary_result["data"]["version"], "status": PRELIMINARY_RESULT_STATUS} if preliminary_result else None,
        "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}",
        "contract": "the curating agent drafts at status draft with its own generated event; it never merges and never "
                    "signs. A preliminary result is never drafted as a finding: what may be drafted from it is its pitfalls and what it "
                    "learned about the data, each marked as seen while exploring"})
    print(f"curation list ({WAY}): {listed['open_notes']} open note(s); curation-list.json sha256 {sha[:12]}")


def not_yet_ended(ev: list) -> None:
    """AG-S4: an exploratory study's notes are resolved only once it has ended, since until then they can still change and its preliminary result can
    still be revised after a review."""
    if not last(ev, "exploration.ended"):
        raise Refused("this exploratory study has not ended: its notes can still change and its preliminary result can still be revised after a "
                      "review. The curating agent waits until `status` says the exploratory study has ended (stage `learn`, "
                      "`hand-over` or `ended`), then resolves each note")


def cmd_resolve(x: Exploration, a) -> None:
    """A note is never deleted: drafted, linked or declined (tools/parts/sf/shared.py), and only once the exploratory study has ended."""
    ev = x.events()
    sf.resolve_note(x, ev, a, x.add, "exploration", guard=lambda: not_yet_ended(ev))
    print(f"{a.note}: {a.disposition} ({WAY})")


def stage_of(x: Exploration) -> dict:
    ev = x.events()
    if not ev:
        return {"way": WAY, "stage": "held-out", "who": "analyst",
                "does": "decide what will not be looked at and start the exploratory study (explore.py start)"}
    start = ev[0]["data"]
    preliminary_result, ended, over = last(ev, "preliminary-result.recorded"), last(ev, "exploration.ended"), last(ev, "handed.over")
    verdict = last(ev, "review.verdict")
    counts = {"analyses": count(ev, "analysis.run"), "analyses_failed": sum(1 for e in ev if e["kind"] == "analysis.run" and e["data"]["exit_code"] != 0),
              "analyses_refused_at_the_guard": count(ev, "analysis.refused"), "choices": count(ev, "choice.recorded"),
              "knowledge_read": count(ev, "knowledge.read"), "listed_and_not_read": len(listed_not_read(ev)),
              "open_notes": [e["data"]["id"] for e in open_notes(ev)]}
    if count(ev, "reviewer.named"):
        counts["reviewers_named"] = sorted({e["data"]["reviewer"] for e in ev if e["kind"] == "reviewer.named"})
    if preliminary_result and count(ev, "preliminary-result.corrected"):
        counts["wording_corrections_to_the_latest_preliminary_result"] = sum(1 for e in ev if e["kind"] == "preliminary-result.corrected" and e["seq"] > preliminary_result["seq"])
    if breached(ev) and not ended:
        here = {"stage": "spoiled", "who": "analyst", "does": "held-out data reached the exploratory study: end it as a stop and say so"}
    elif not last(ev, "knowledge.listed"):
        here = {"stage": "read-what-is-known", "who": "analyst", "does": "list and read the knowledge that bears on the question (explore.py known, read)"}
    elif ended:
        if ended["data"]["outcome"] == "preliminary-result" and not over:
            here = {"stage": "hand-over", "who": "coordinating agent", "does": "hand the preliminary result to a confirmatory study (explore.py hand-over), or leave it"}
            blockers = handover_problems(x, ev)
            if blockers:
                here.update(stage="review", who="review agent", still_needs=blockers)
        elif open_notes(ev):
            here = {"stage": "learn", "who": "curating agent", "does": "every open note drafted, linked or declined (explore.py curation-list, resolve)"}
        else:
            here = {"stage": "ended"}
        here["outcome"] = ended["data"]["outcome"]
        if over:
            here["handed_over_to"] = over["data"]["study_id"]
    elif not preliminary_result:
        here = {"stage": "explore", "who": "analyst", "does": "analysis, record choices and notes, then write up the preliminary result or end as a note, a method or a stop"}
        if not reviewers(ev, len(ev)):
            here["before_a_preliminary_result"] = ("the coordinating agent names the reviewer (explore.py reviewer); `preliminary result` is refused until "
                                     "a reviewer is named")
    elif not verdict or not review_stands(ev):
        here = {"stage": "review", "who": "review agent", "does": "pick holes in the preliminary result (explore.py review)",
                "not_yet": "the analyst does not `end`, and the curating agent does not `resolve`, until the latest preliminary result is reviewed"}
    else:
        said = decision_now(ev)
        answer = said["data"]["answer"] if said else None
        changes = open_changes(ev)
        if not said and changes:
            here = {"stage": "revise-or-end", "who": "analyst", "last_review": verdict["data"]["verdict"],
                    "points_that_change_the_conclusion": common.points_in_words(changes),
                    "does": "the last review raised points that change the conclusion: revise the preliminary result (a new version, reviewed again), "
                            "or end the exploratory study as a note or a stop. The scientist may end the review rounds instead, told to the "
                            "coordinating agent (explore.py told-the-agent --about end-reviews); the decision is then asked with these "
                            "points shown plainly",
                    "not_yet": "no decision is asked while these points are open"}
        elif answer == "worth-testing":
            here = {"stage": "revise-or-end", "who": "analyst", "last_review": verdict["data"]["verdict"],
                    "does": "a person said the preliminary result is worth testing: end the exploratory study on it (explore.py end --outcome preliminary result), or "
                            "revise it (a new version is reviewed and answered again)",
                    "not_yet": "the curating agent waits for the end"}
        elif answer == "try-something-else":
            here = {"stage": "explore", "who": "analyst", "next_question": said["data"]["direction"],
                    "does": "a person asked for another direction: explore it, then write up a new version of the preliminary result, which is reviewed and answered again"}
        elif answer == "needs-an-expert":
            here = {"stage": "decision", "who": "people", "waiting_for": said["data"]["expertise"],
                    "does": "the preliminary result waits for a person with this expertise; their decision on the same preliminary result decides"}
        else:
            here = {"stage": "decision", "who": "people", "last_review": verdict["data"]["verdict"],
                    "does": "a person says whether the reviewed preliminary result is worth testing, in their own words, to the coordinating agent, "
                            "which records them (explore.py told-the-agent) (typed, with explore.py decision --local-practice, it is practice). The question can be drafted with explore.py ask-decision",
                    "not_yet": "no agent ends the exploratory study as a preliminary result, or hands it over, before a person says it is worth testing"}
        ended_by = rounds_ended(ev)
        if ended_by:
            here["review_rounds_ended"] = (f"told the agent by {ended_by['data']['told_by']} (in their words: \"{ended_by['data']['in_words']}\"), "
                                           f"after REVIEW-{ended_by['data']['of_review']:03d}; standing: {TOLD}")
        if open_points(ev):
            here["open_points_of_the_last_review"] = common.points_in_words(open_points(ev))
        if said:
            here["decision"] = decision_in_words(ev, said)
            here["in_plain_words"] = sf.common.plain_standing(f"your answer to \"is it worth testing?\" ({common.decision_label(said['data']['answer'])})",
                                                              decision_standing(ev, said),
                                                              sf.one_scientist(x))
    if preliminary_result:
        counts["preliminary_result_json_sha256"] = preliminary_result_on_file(ev)["data"]["json_sha"]
        counts["estimate"] = estimate_line(json.loads((x.d / "preliminary-result.json").read_text())).replace("**", "")
    if preliminary_result:
        counts["overclaiming"] = sf.flags_in_words(preliminary_result_overclaiming(x, ev))[:20]
        if "published" not in json.loads((x.d / "preliminary-result.json").read_text()):
            counts["preliminary_result_check_warnings"] = [NO_PUBLISHED]
    given = [e for e in ev if e["kind"] == "decision.recorded"]
    if given:
        counts["decisions_of"] = [{"seq": e["seq"], "answer": e["data"]["answer"], "by": e["actor"], "of_preliminary_result_version": e["data"]["of_preliminary_result_version"],
                               "standing": decision_standing(ev, e)} for e in given]
    if count(ev, "judgement.asked"):
        counts["judgement_calls"] = [{"call": j["asked"]["data"]["id"], "choices": j["asked"]["data"]["choices"],
                                      "answered": bool(j["answered"]), "question": j["asked"]["data"]["question"]} for j in judgement_calls(ev)]
    counts["analyses_by_sandbox"] = sandbox_counts(ev)
    counts["working_data_declared"] = (start["held_out"].get("working") or {}).get("places") or []
    counts["fit"] = " ".join(sf.fit_in_words(last(ev, "fit.noted"))[:2])
    counts.update(sf.own_claim_status(ev))
    return {"way": WAY, "exploration": start["id"], "question": start["question"], **here, **counts,
            "models_recorded": {"by_actor": sf.models_recorded(ev), "note": "declared by whoever called the tool; nothing proves which model answered"},
            "held_out": {k: start["held_out"].get(k) for k in ("how", "window", "sites", "releases", "cut_off")},
            "says": "nothing here is a finding; an exploratory study ends in a preliminary result, a note, a method or a stop"}


# the stages of an exploratory study as a person reads them at a terminal (0.48.1); the JSON keeps the names
EXPLORE_STAGE_WORDS = {"held-out": "not started: the data a later test will need is held out first",
                       "read-what-is-known": "reading what is known, before the first analysis",
                       "explore": "exploring", "review": "the preliminary result waits for a review by an agent that did none of the work",
                       "revise-or-end": "the preliminary result is being revised, or the exploratory study ended",
                       "decision": "is it worth testing? (it waits on a person)", "hand-over": "ready to hand over to a confirmatory study",
                       "learn": "ended; its open notes wait for the curating agent", "ended": "ended",
                       "spoiled": "spoiled: held-out data reached it; it ends as a stop"}
OUTCOME_WORDS = {"preliminary-result": "a preliminary result", "preliminary-result-noted": "a preliminary result, not worth testing, noted"}


def status_in_plain_words(st: dict, one: bool) -> list:
    """`explore.py status` for a person at a terminal: short sentences in the scientist's words, no JSON (0.48.1; --json, and any
    output that is not a terminal, gives the JSON as it was)."""
    stage = EXPLORE_STAGE_WORDS.get(st.get("stage"), str(st.get("stage")))
    if st.get("outcome"):
        stage = f"ended, as {OUTCOME_WORDS.get(st['outcome'], st['outcome'])}" + (f", handed over to {st['handed_over_to']}" if st.get("handed_over_to") else "")
    out = [f"{st.get('exploration', 'The exploratory study')}: {stage}.", f"The question: {st.get('question')}"]
    sa = st.get("held_out") or {}
    w = sa.get("window") or {}
    if sa.get("how") and sa["how"] != "nothing":
        out.append(f"Held out: {sa['how']}" + (f", {w.get('start')} to {w.get('end') or 'onward'}" if w else "")
                   + (f", after the cut-off {sa['cut_off']}" if sa.get("cut_off") else "") + ".")
    if "analyses" in st:
        calls = st.get("judgement_calls") or []
        out.append(f"Analyses: {st['analyses']} ({st.get('analyses_failed', 0)} failed, {st.get('analyses_refused_at_the_guard', 0)} refused at the hold-out guard); "
                   f"choices recorded: {st.get('choices', 0)}" + (f"; judgement calls put to the scientist: {len(calls)}, "
                                                                  f"{sum(1 for c in calls if c.get('answered'))} answered" if calls else "") + ".")
    if st.get("estimate"):
        est = str(st["estimate"]).removeprefix("The estimate. ").strip()
        out.append("The preliminary result. " + est + ("" if est.endswith((".", "!", "?")) else "."))
    if st.get("open_points_of_the_last_review") or st.get("points_that_change_the_conclusion"):
        out.append("Open points of the last review: " + str(st.get("points_that_change_the_conclusion") or st.get("open_points_of_the_last_review")))
    given = st.get("decisions_of") or []
    if given:
        g = given[-1]
        out.append(sf.common.plain_standing(f"Is it worth testing? {common.decision_label(g['answer']).capitalize()}", g.get("standing"), one) + ".")
    if st.get("who") and st.get("stage") not in ("ended",):
        out.append("Who acts next: " + ("a person." if st["who"] == "people" else f"the {st['who']}."))
    if st.get("fit"):
        out.append("Fit note: " + str(st["fit"]).replace("**", ""))
    out.append("Open notes: " + (", ".join(st.get("open_notes") or []) or "none") + ".")
    return out


def cmd_status(x: Exploration, a) -> None:
    st = stage_of(x)
    if sys.stdout.isatty() and not getattr(a, "json", False):  # a person at a terminal reads sentences; a script or an agent the JSON
        print("\n".join(status_in_plain_words(st, sf.one_scientist(x))))
        return
    print(json.dumps(st, indent=1))


def trail_of(ev: list) -> dict:
    """What was tried, from the exploratory study log only (factory version 0.49.0): each analysis, each figure an analysis drew, each choice, and each dead
    end (an analysis that failed, one refused at the hold-out guard, a direction dropped on your answer, an exploratory study ended without a preliminary result), in order;
    from 0.49.1 also each judgement call put to the scientist with their answer, each early answer, and each note."""
    rows, out = [], {"analyses": [], "figures": [], "choices": [], "dead_ends": [], "told": [], "notes": []}

    def row(kind, ref, words, seq):
        rows.append({"n": len(rows) + 1, "kind": kind, "ref": ref, "what": " ".join(str(words).split()), "seq": seq})
    for e in ev:
        d = e["data"]
        if e["kind"] == "analysis.run":
            script = next((Path(str(w)).name for w in d.get("argv") or [] if str(w).endswith((".py", ".R", ".jl", ".sh"))), "a script")
            ran = "ran" if d.get("exit_code") == 0 else f"failed (exit {d.get('exit_code')})"
            out["analyses"].append({"id": d["id"], "script": script, "exit_code": d.get("exit_code"), "why": d.get("why"), "seq": e["seq"]})
            row("analysis", d["id"], f"{script}: {ran}" + (f"; {d['why']}" if d.get("why") else ""), e["seq"])
            for f in d.get("figures") or []:
                out["figures"].append({"file": f["file"], "analysis": d["id"], "seq": e["seq"]})
                row("figure", f["file"], f"drawn by {d['id']}", e["seq"])
            if d.get("exit_code") != 0:
                out["dead_ends"].append({"what": "an analysis that failed", "ref": d["id"], "seq": e["seq"]})
                row("dead end", d["id"], "the analysis failed, and nothing rests on it", e["seq"])
        elif e["kind"] == "analysis.refused":
            why = (d.get("refused_because") or ["it reached for what was held out"])[0]
            out["dead_ends"].append({"what": "an analysis refused at the hold-out guard", "ref": None, "why": why, "seq": e["seq"]})
            row("dead end", "-", f"an analysis refused at the hold-out guard: {why}", e["seq"])
        elif e["kind"] == "early.answered":  # factory version 0.49.1: an early answer, told the agent
            out["told"].append({"what": "an early answer", "question": d.get("question"), "in_words": d.get("in_words"), "seq": e["seq"]})
            row("told", "-", f"asked: {d.get('question')} Told the agent by {d.get('told_by')}: \"{d.get('in_words')}\"", e["seq"])
        elif e["kind"] == "judgement.asked":
            out["told"].append({"what": "a judgement call", "id": d.get("id"), "question": d.get("question"), "seq": e["seq"]})
            row("call", d.get("id") or "-", f"asked, on {', '.join(d.get('choices') or [])}: {d.get('question')}", e["seq"])
        elif e["kind"] == "judgement.answered":
            out["told"].append({"what": "an answer to a judgement call", "id": d.get("call"), "in_words": d.get("in_words"), "seq": e["seq"]})
            row("told", d.get("call") or "-", f"told the agent by {d.get('told_by')}: \"{d.get('in_words')}\""
                + (f" (chose: {d['chose']})" if d.get("chose") else ""), e["seq"])
        elif e["kind"] == "note.raised":
            out["notes"].append({"id": d.get("id"), "seq": e["seq"]})
            row("note", d.get("id") or "-", str(d.get("summary") or d.get("title") or d.get("text") or "a note raised"), e["seq"])
        elif e["kind"] == "choice.recorded":
            out["choices"].append({k: d.get(k) for k in ("id", "choice", "alternatives", "after_analyses")} | {"seq": e["seq"]})
            row("choice", d["id"], f"{d.get('choice')} (instead of {'; '.join(map(str, d.get('alternatives') or [])) or 'nothing named'}), "
                f"written down after {d.get('after_analyses', 0)} {'analysis' if d.get('after_analyses', 0) == 1 else 'analyses'}", e["seq"])
        elif e["kind"] == "decision.recorded" and d.get("answer") in ("try-something-else", "not-worth-testing"):
            said = d.get("direction") or d.get("reason") or ""
            out["dead_ends"].append({"what": f"preliminary result version {d.get('of_preliminary_result_version')}: {common.decision_label(d['answer'])}",
                                     "ref": f"preliminary result v{d.get('of_preliminary_result_version')}", "said": said, "seq": e["seq"]})
            row("dead end", f"preliminary result v{d.get('of_preliminary_result_version')}", f"{common.decision_label(d['answer'])}" + (f": {said}" if said else ""), e["seq"])
        elif e["kind"] == "exploration.ended" and d.get("outcome") not in ("preliminary-result", "preliminary-result-noted"):
            out["dead_ends"].append({"what": f"the exploratory study ended as {d.get('outcome')}", "ref": None, "said": d.get("summary"), "seq": e["seq"]})
            row("dead end", "-", f"ended as {d.get('outcome')}" + (f": {d['summary']}" if d.get("summary") else ""), e["seq"])
    out["rows"] = rows
    return out


def trail_in_words(name: str, t: dict) -> list:
    """The trail as a person reads it at a terminal: one sentence of counts, then a compact table, a short sentence to a row."""
    calls = sum(1 for x in t.get("told") or [] if x["what"] == "a judgement call")
    early = sum(1 for x in t.get("told") or [] if x["what"] == "an early answer")
    head = (f"What was tried in {name}, from its log: {len(t['analyses'])} {'analysis' if len(t['analyses']) == 1 else 'analyses'}, {len(t['figures'])} figure(s), {len(t['choices'])} "
            f"choice(s), {calls} judgement call(s) put to you, {early} early answer(s), {len(t.get('notes') or [])} note(s) and "
            f"{len(t['dead_ends'])} dead end(s).")
    if not t["rows"]:
        return [head, "Nothing has been tried yet."]
    import textwrap
    w = max(len(r["ref"]) for r in t["rows"])
    preliminary_result = 2 + 3 + 2 + 8 + 2 + w + 2
    width = max(40, (shutil.get_terminal_size((120, 24)).columns or 120) - preliminary_result)
    out = [head, "", f"  {'#':>3}  {'what':<8}  {'which':<{w}}  in plain words"]
    for r in t["rows"]:  # factory version 0.49.1: long words wrap at word breaks, never cut
        parts = textwrap.wrap(r["what"], width, break_long_words=False, break_on_hyphens=False) or [""]
        out.append(f"  {r['n']:>3}  {r['kind']:<8}  {r['ref']:<{w}}  {parts[0]}")
        out += [" " * preliminary_result + more for more in parts[1:]]
    return out


def cmd_trail(x: Exploration, a) -> None:
    """What was tried (analyses, figures, choices, dead ends), from the log only: sentences at a terminal, JSON otherwise or with --json."""
    t = trail_of(x.events())
    name = x.started()["data"].get("id") or x.d.name
    if sys.stdout.isatty() and not getattr(a, "json", False):
        print("\n".join(trail_in_words(name, t)))
        return
    print(json.dumps({"exploration": name, **t}, indent=1))


def check_log(x: Exploration, posted: list | None = None) -> list:
    try:
        ev = x.events()
        p = x._chain(ev)
    except Refused as r:
        return [str(r)]
    if p:
        return [q.replace("study log", "exploratory study log") for q in p]
    if not ev or ev[0]["kind"] != "exploration.started":
        return ["the log does not begin with the start of an exploratory study"]
    start = ev[0]
    sa = start["data"]["held_out"]
    p += [f"event {e['seq']} ({e['kind']}) does not say it is exploring" for e in ev if e["data"].get("way") != WAY]
    p += [f"event {e['seq']} ({e['kind']}) was written by an agent and names no model: every event an agent writes records the model that wrote it"
          for e in ev if str(e["actor"]).startswith("agent:") and not e.get("model")]
    try:
        on_file = json.loads(x.held_out_data_path.read_text()).get("held_out")
    except (OSError, ValueError):
        on_file = None
    if on_file != sa:
        p.append("held-out-data.json is not what the log says was held out")
    sa = held_out_located(sa, x)
    if sf.sha_file(x.d / "request.md") != start["data"]["request"]["sha"]:
        p.append("request.md is not the request the exploratory study was started with")
    mark = f"{start['seq']}:{start['hash']}"
    mine = [ln for ln in record_lines(x.record()) if ln.get("started") == mark]
    if not any(ln.get("kind") == "explored" and ln.get("key") == subject_key(sa["subject"]) for ln in mine):
        p.append("the record of what has been unblinded does not hold this exploratory study's explored line")
    if sa["how"] != "nothing" and not any(ln.get("kind") == "held-out" and ln.get("held_out", {}).get("window") == sa.get("window") for ln in mine):
        p.append("the record of what has been unblinded does not hold what this exploratory study held out")
    for e in ev:
        d = e["data"]
        if e["kind"] == "analysis.run":
            if sf.sha_file(x.d / f"output-records/{d['id']}.json") != d["output_record_sha"]:
                p.append(f"the output record of {d['id']} is missing or was changed")
            if sf.sha_file(x.d / f"output-records/{d['id']}.out.txt") != d["output_sha"]:
                p.append(f"the output of {d['id']} is missing or was changed")
        elif e["kind"] == "review.verdict" and sf.sha_file(x.d / d["file"]) != d["sha"]:
            p.append(f"review {d['n']} ({d['file']}) is missing or was changed")
        elif e["kind"] == "note.raised" and sf.sha_file(x.d / "notes" / f"{d['id']}.json") != d["sha"]:
            p.append(f"{d['id']} is missing or was changed (the log keeps its words)")
        elif e["kind"] == "decision.asked" and sf.sha_file(x.d / d["file"]) != d["sha"]:
            p.append(f"the decision question {d['file']} is missing or was changed")
        elif e["kind"] == "judgement.asked" and sf.sha_file(x.d / d["file"]) != d["sha"]:
            p.append(f"the judgement call {d['file']} is missing or was changed")
        elif e["kind"] == "preliminary-result.corrected" and d.get("minor") and not any(
                r["kind"] == "review.verdict" and r["data"]["n"] == d["minor"]["review"] and r["seq"] < e["seq"] for r in ev):
            p.append(f"correction {d['n']} says it takes a minor point of REVIEW-{d['minor']['review']:03d}, which the log does not hold before it")
    for e in ev:
        if e["kind"] == "analysis.run":
            for fig in e["data"].get("figures") or []:
                if sf.sha_file(x.d / fig["file"]) != fig["sha256"]:
                    p.append(f"the figure {fig['file']} of {e['data']['id']} is missing or was changed")
            if e["data"].get("err_sha") and sf.sha_file(x.d / f"output-records/{e['data']['id']}.err.txt") != e["data"]["err_sha"]:
                p.append(f"the standard error of {e['data']['id']} is missing or was changed")
    preliminary_result = preliminary_result_on_file(ev)
    if preliminary_result:
        for name, key in (("preliminary-result.json", "json_sha"), ("preliminary-result.md", "md_sha")):
            if sf.sha_file(x.d / name) != preliminary_result["data"][key]:
                p.append(f"{name} is not the preliminary result the log recorded")
    over = last(ev, "handed.over")
    if over and sf.sha_file(x.d / "hand-over/request.md") != over["data"]["request_sha"]:
        p.append("hand-over/request.md is not what was handed over")
    p += [f"held-out data is in the workspace ({q})" for q in held_out_present(sa)]
    p += [f"held-out data reached the exploratory study at {e['data']['analysis']}: {'; '.join(e['data']['what'][:2])}" for e in breached(ev)]
    for mark in posted or []:
        seq, _, h = str(mark).partition(":")
        if not (seq.isdigit() and int(seq) < len(ev) and ev[int(seq)]["hash"] == h):
            p.append(f"the log does not contain the posted fingerprint {mark}")
    _tracked, committed = x.committed_log()
    if committed is not None and not x.log.read_text().startswith(committed):
        p.append("the exploratory study log is not the log that was last committed with more added to it: it was rewritten or cut "
                 "short since the commit. A log is only ever added to")
    return p


def cmd_check_log(x: Exploration, a) -> None:
    problems = check_log(x, a.anchor)
    for q in problems:
        print("check-log:", q)
    if problems:
        raise Refused(f"{len(problems)} problem(s): the exploratory study log or its files do not check out")
    ev = x.events()
    print(f"check-log: PASS ({WAY}; {len(ev)} events, fingerprint {ev[-1]['seq']}:{ev[-1]['hash']}). As with the study log, "
          "a rewritten log shows only against a fingerprint posted outside the workspace or, in git, against the last commit and no "
          "earlier one: a log rewritten and then committed again passes this check.")


README_PARTS = ("**What it computes.**", "**On what inputs.**", "**Known limits.**")  # what the agent's README of a promoted method says
SIMULATION_STUDY = """# /// script
# requires-python = ">=3.11"
# dependencies = DEPENDENCIES
# ///
\"\"\"Simulation study of the promoted method NAME, written by `explore.py promote`.

Each case is an analysis of the exploratory study the method came from: the files it was given and the output its script
printed. This runs the script on each case's files, in a folder of its own, and compares what it prints with what
the analysis printed, byte for byte. The checksum of every case file is written below, so a case changed after the
promotion fails here, and the registration that binds this file binds the cases with it.

  uv run simulation_study.py [--out OUTPUT-RECORD.json]

Exit 0 when every case reproduces; 1 otherwise.
\"\"\"
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / SCRIPT_NAME
CASES = CASE_SHAS


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    results = []
    for case, files in sorted(CASES.items()):
        folder = HERE / "simulation-study" / case
        changed = [rel for rel, h in files.items() if not (folder / rel).is_file() or sha(folder / rel) != h]
        if changed:
            results.append({"case": case, "passed": False, "why": "case files changed since the promotion: " + ", ".join(changed)})
            continue
        c = json.loads((folder / "case.json").read_text())
        with tempfile.TemporaryDirectory() as t:
            for rel in c["inputs"]:
                (Path(t) / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(folder / "inputs" / rel, Path(t) / rel)
            done = subprocess.run([sys.executable, str(SCRIPT), *c["args"]], cwd=t, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        same = done.returncode == 0 and done.stdout == (folder / "expected.out.txt").read_text()
        results.append({"case": case, "passed": same, "why": "" if same else f"exit {done.returncode}; the output differs from what the analysis printed"})
    passed = sum(r["passed"] for r in results)
    output_record = {"method": NAME_JSON, "script_sha256": sha(SCRIPT), "cases": len(results), "passed": passed, "results": results}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(output_record, indent=1) + "\\n")
    for r in results:
        print(("pass  " if r["passed"] else "FAIL  ") + r["case"] + (f": {r['why']}" if r["why"] else ""))
    good = bool(results) and passed == len(results)
    print(f"simulation study of NAME: {'PASS' if good else 'FAIL'} ({passed} of {len(results)})")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
"""


def inline_dependencies(script: Path) -> list:
    """The `dependencies` of a script's inline header (PEP 723), so the method's tests run in the same environment."""
    text = script.read_text(errors="replace")
    block = re.search(r"^# /// script\n((?:#.*\n)+?)# ///", text, re.M)
    if not block:
        return []
    try:
        meta = tomllib.loads("\n".join(ln[2:] if ln.startswith("# ") else ln[1:] for ln in block.group(1).splitlines()))
    except (tomllib.TOMLDecodeError, ValueError):
        return []
    deps = meta.get("dependencies") or []
    return [str(d) for d in deps] if isinstance(deps, list) else []


def not_working_data(x: "Exploration", sa: dict, placed: list) -> str | None:
    """Why an analysis's inputs are not the exploratory study's working data as it stood, or None: under a release held out, a working
    file that is not the file the start bound, by checksum, and any input that holds a date past the cut-off or rows the
    tool cannot date. A promoted method's cases are working data and never what was held out (A4-07)."""
    cut = sa.get("cut_off")
    if not cut:
        return None
    bound = {str(Path(os.path.normpath(x.d / b["path"])).resolve()): b["sha256"] for b in sa.get("bound") or []}
    places = working_places(x)
    for f in placed:
        if f.get("role") == "script":
            continue
        real = Path(os.path.normpath(x.d / f["from"])).resolve()
        if any(real == q or real.is_relative_to(q) for q in places) and not real.is_relative_to(x.d) and bound.get(str(real)) != f.get("sha256"):
            return f"`{f['from']}` is not a working file the start bound, as it stood"
        later, undated = release_problems_in_file(real, cut)
        if later or undated:
            return f"`{f['from']}` holds " + (f"dates past the cut-off {cut} ({', '.join(later[:2])})" if later else f"{len(undated)} row(s) the tool cannot date")
    return None


def cmd_promote(x: Exploration, a) -> None:
    """An analysis's script that proved useful becomes a method: copied under methods/<name>/, with the exploratory study's runs of it as its
    first simulation cases, the agent's README, a test file the study tool can run, and where it came from. It is a change
    to the factory: `sf.py log-change` records it with a prediction, and `check_factory.py` validates it."""
    ev = x.events()
    start = x.started()
    if breached(ev):
        raise Refused("this exploratory study is spoiled (held-out data reached it); nothing from it becomes a method")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", str(a.name or "")):
        raise Refused("`--name` names the method: lower-case letters, digits and hyphens, such as gain-with-intercept")
    e = next((e for e in ev if e["kind"] == "analysis.run" and e["data"]["id"] == a.analysis), None)
    if e is None or e["data"]["exit_code"] != 0 or not e["data"].get("ran_in"):
        raise Refused(f"{a.analysis} is not an analysis of this exploratory study that ran in a scratch folder and passed; a method is promoted from one that did")
    output_record = json.loads((x.d / f"output-records/{e['data']['id']}.json").read_text())
    script = Path(os.path.normpath(x.d / output_record["script"]["word"]))
    if sf.sha_file(script) != e["data"]["script_sha"]:
        raise Refused(f"the script of {a.analysis} is not the script that was logged; nothing is promoted")
    came = sf.method_provenance(a.from_library) if getattr(a, "from_library", None) else None  # factory version 0.55.0
    methods = Path(os.path.abspath(a.methods))
    dest = methods / a.name
    if dest.exists():
        raise Refused(f"{dest} exists; a promoted method is a new folder, and a change to an existing method is a change of its own")
    try:
        readme = Path(a.readme).read_text()
    except (OSError, TypeError):
        raise Refused("`--readme` names the README you wrote: what it computes, on what inputs, and its known limits")
    missing = [part for part in README_PARTS if not re.search(re.escape(part) + r"\s+\S+(\s+\S+){3,}", readme)]
    if missing:
        raise Refused("the README says, each in a sentence or more: " + ", ".join(missing))
    runs = [r for r in ev if r["kind"] == "analysis.run" and r["data"]["script_sha"] == e["data"]["script_sha"] and r["data"]["exit_code"] == 0
            and r["data"].get("ran_in")]
    sa = held_out_located(start["data"]["held_out"], x)
    left_out = {r["data"]["id"]: why for r in runs for why in [not_working_data(x, sa, r["data"]["ran_in"].get("placed") or [])] if why}
    if a.analysis in left_out:
        raise Refused(f"{a.analysis} was given what is not the exploratory study's working data as it stood ({left_out[a.analysis]}); nothing is promoted")
    runs = [r for r in runs if r["data"]["id"] not in left_out]
    dest.mkdir(parents=True)
    try:
        shutil.copyfile(script, dest / script.name)
        cases = {}
        for r in runs:
            how, lid = r["data"]["ran_in"], r["data"]["id"]
            folder = dest / "simulation-study" / lid
            (folder / "inputs").mkdir(parents=True)
            at_script = next(f["at"] for f in how["placed"] if f["role"] == "script")
            inputs = []
            for f in how["placed"]:
                if f["role"] == "script":
                    continue
                src = Path(os.path.normpath(x.d / f["from"]))
                if sf.sha_file(src) != f["sha256"]:
                    raise Refused(f"`{f['from']}` is not the file {lid} was given; nothing is promoted")
                (folder / "inputs" / f["at"]).parent.mkdir(parents=True, exist_ok=True)
                place_working(src, folder / "inputs" / f["at"], f["sha256"])  # what the analysis was given: a Parquet file as the tool wrote it
                inputs.append(f["at"])
            out = (x.d / f"output-records/{lid}.out.txt").read_text()
            if sf.sha_text(out) != r["data"]["output_sha"]:
                raise Refused(f"the output of {lid} is not what was logged; nothing is promoted")
            (folder / "expected.out.txt").write_text(out.split("\n", 1)[1] if out.startswith(f"[{WAY}: output of {lid}]\n") else out)
            words = how["argv_as_run"]
            (folder / "case.json").write_text(json.dumps({"analysis": lid, "why": r["data"]["why"], "args": words[words.index(at_script) + 1:],
                                                          "inputs": inputs, "from_exploration": start["data"]["id"]}, indent=1) + "\n")
            cases[lid] = {rel.relative_to(folder).as_posix(): sf.sha_file(rel) for rel in sorted(folder.rglob("*")) if rel.is_file()}
        test = (SIMULATION_STUDY.replace("DEPENDENCIES", json.dumps(inline_dependencies(script))).replace("SCRIPT_NAME", repr(script.name))
                .replace("CASE_SHAS", json.dumps(cases, indent=1, sort_keys=True)).replace("NAME_JSON", json.dumps(a.name)).replace("NAME", a.name))
        (dest / "simulation_study.py").write_text(test)
        provenance = (f"\n\n## Where it came from\n\nPromoted by {a.by}" + (f" (model {x.model} as declared)" if x.model else "")
                      + f" from {start['data']['id']} ({WAY}), the script of {a.analysis} (sha256 {e['data']['script_sha']}). Its first simulation "
                      f"cases are the {len(cases)} {'analysis' if len(cases) == 1 else 'analyses'} of that exploratory study that ran it: {', '.join(sorted(cases))}. They hold the exploratory study's "
                      "working data, never data it held out. `simulation_study.py` runs them; a confirmatory study that uses this method runs "
                      "it as a dry run, and the study tool refuses its tests and its registration until that passes. A preliminary result is not a finding, and "
                      "neither is a method: it is a tool that worked here.\n")
        if came:
            provenance = provenance.rstrip("\n") + sf.method_provenance_words(came)
        (dest / "README.md").write_text(readme.rstrip() + provenance)
        method = {"promoted": True, "name": a.name, "script": {"file": script.name, "sha256": e["data"]["script_sha"]},
                  "tests": {"file": "simulation_study.py", "sha256": sf.sha_file(dest / "simulation_study.py")},
                  "readme": {"file": "README.md", "sha256": sf.sha_file(dest / "README.md")},
                  "from": {"exploration": start["data"]["id"], "analysis": a.analysis, "analyses": sorted(cases), "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}"},
                  "cases": cases, "by": a.by, "model": x.model, "at": sf.now(), **({"from_library": came} if came else {}),
                  "change_log": "a promotion is a change to the factory: record it with `sf.py log-change`, naming methods/" + a.name + ", with a prediction"}
        (dest / "method.json").write_text(json.dumps(method, indent=1, sort_keys=True) + "\n")
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    x.add(a.by, "method.promoted", {"name": a.name, "folder": os.path.relpath(dest, x.d), "analysis": a.analysis, "cases": sorted(cases),
                                    **({"from_library": came["library"]} if came else {}),
                                    "script_sha": e["data"]["script_sha"], "method_json_sha": sf.sha_file(dest / "method.json"),
                                    **({"left_out": left_out} if left_out else {})})
    print(f"promoted {a.analysis} to the method {a.name} ({WAY}): {dest} with {len(cases)} simulation case(s)"
          + (f"; left out, because they were not given the working data as it stood: " + "; ".join(f"{k}: {v}" for k, v in sorted(left_out.items()))
             if left_out else "") + ". This is a change to the factory: "
          f"record it with `sf.py log-change` naming methods/{a.name}, with a prediction, then run `check_factory.py`, which validates the method")


def cmd_fit(x: Exploration, a) -> None:
    """The coordinating agent's fit note at intake: how well the question suits agents, a verdict, and what it needs from a person."""
    ev = x.events()
    x.started()
    data = sf.record_fit(x, ev, a.by, a.file)
    x.add(a.by, "fit.noted", data)
    print(f"fit note recorded ({WAY}; advice, it blocks nothing): " + sf.fit_in_words(last(x.events(), "fit.noted"))[0])


def cmd_contribution(x: Exploration, a) -> None:
    """Write who did each step of this exploratory study, drawn from its log, as contribution.md and contribution.json: a paragraph
    a scientist can paste into a paper, and what the log cannot show."""
    ev = x.events()
    start = x.started()
    fresh = (start["data"]["held_out"].get("held_out_data") or {})
    model = None
    with contextlib.suppress(OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError):
        model = yaml.safe_load(Path(fresh["file"]).read_text())["proposed"]["model"]
    extra = [{"kind": "held-out-data.proposed", "actor": fresh["proposed_by"], "model": model, "data": {}}] if fresh.get("proposed_by") else []
    c = sf.contribution([(f"the exploratory study {start['data']['id']}", ev)], sf.roles_of(sf.FACTORY), extra, {})
    lines = sf.contribution_lines(c, f"{start['data']['id']} ({WAY}; a preliminary result, not a finding)")
    if not getattr(a, "print_only", False):  # --print-only: the same statement, and no file written (the factory server's read tool)
        (x.d / "contribution.md").write_text("\n".join(lines))
        write_json(x.d / "contribution.json", c)
    print("\n".join(lines))


def cmd_fingerprint(x: Exploration, a) -> None:
    ev = x.events()
    if not ev:
        raise Refused("the exploratory study is not started")
    print(f"{ev[-1]['seq']}:{ev[-1]['hash']}")


# ---- the self-test --------------------------------------------------------
def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/explore.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    said = {"start": "data is held out first: a proposal of the held-out data, all of it, or nothing with a reason", "fit": "the coordinating agent's fit note at intake",
            "known": "what is known that bears on the question, listed", "read": "a page read, by checksum, and what it takes from it",
            "run": "a script run on working data in a scratch folder, sandboxed and logged",
            "recheck": "a logged analysis run again and compared, or a reviewer's variant, logged nowhere", "choice": "a choice made after looking, with its alternatives",
            "note": "something missing or wrong, with evidence", "preliminary-result": "what seems true, with its numbers checked against the analyses",
            "correct": "a one-phrase correction of a preliminary result's wording", "reviewer": "the coordinating agent names the reviewer, before any preliminary result",
            "review": "the named reviewer's verdict on the preliminary result it read", "ask-decision": "the question to a person about a reviewed preliminary result",
            "ask-the-scientist": "a judgement call that decides the answer, put to the scientist with its options",
            "told-the-agent": "what the person told the agent, in their words: the decision, the end of the review rounds, a judgement call", "decision": "the person's decision, typed (practice)",
            "end": "the exploratory study ends: a preliminary result, a stop, or a preliminary result noted", "hand-over": "a preliminary result with its decision handed to a confirmatory study",
            "promote": "a useful analysis made a method with its simulation study", "check-study": "a confirmatory study's plan holds out what this exploratory study held out",
            "curation-list": "open notes, for the curating agent", "resolve": "a note drafted, linked or declined", "status": "where the exploratory study stands",
            "trail": "what was tried, from the log only: analyses, figures, choices and dead ends, as a compact table",
            "check-log": "everything re-checked from the files", "fingerprint": "the log's fingerprint, to post outside the workspace",
            "contribution": "who did each step, from the log", "selftest": "the tool tests itself, attacks included"}
    ap = argparse.ArgumentParser(description=_grouped_help("explore.py", "explore: the exploring tool. An agent explores working data freely, "
                                                           "every analysis sandboxed and logged, after holding out the data a later test will need.", [
        ("For agents:", ["start", "fit", "known", "read", "run", "recheck", "choice", "note", "preliminary-result", "correct", "reviewer", "review",
                         "ask-decision", "ask-the-scientist", "told-the-agent", "end", "hand-over", "promote", "check-study", "curation-list", "resolve", "status", "trail",
                         "check-log", "fingerprint", "contribution"]),
        ("For people (an agent may not):", ["decision --local-practice"]),
        ("For maintainers:", ["selftest"])], said), formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="<command>")

    def add(name, fn, *args):
        p = sub.add_parser(name, allow_abbrev=False)  # no option is taken by its first letters: `--b` is not `--by`
        p.add_argument("--exploration", required=True, help="the exploratory study directory")
        if by in args:
            args = (*args, model, cost)
        for names, kw in args:
            p.add_argument(*names, **kw)
        p.set_defaults(fn=fn)
        return p

    by = (["--by"], {"required": True, "help": "who acts: agent:<id> (or human:<id> for a person exploring)"})
    model = (["--model"], {"default": None, "help": "the model that acts, when an agent does: required with --by agent:<id>, declared by "
                                                    "the caller and recorded in the event; a person's event needs none"})
    factory = (["--factory"], {"default": None, "help": "the factory whose decision this follows (default: factory/ beside the tools); its "
                                                        "code must be this package's own"})
    cost = (["--cost"], {"default": None, "help": "optional, for an agent's event: what its step cost, as NAME=NUMBER pairs ("
                                                  + ", ".join(sf.COST_KEYS) + "), declared by the caller like the model and proven by nothing"})
    add("start", cmd_start, by, (["--id"], {"required": True}), (["--question"], {"required": True}),
        (["--request"], {"required": True, "help": "the request, in the scientist's own words; bound by checksum"}),
        (["--subject"], {"default": None, "help": "key=value,key=value: what the data is about, as the proposal names it (required with "
                                                  "--nothing-held-out). The keys are yours to choose (reach_id, gauge, product); a later plan's "
                                                  "`pair` must carry the same keys and values, matched through case and spacing only"}),
        (["--boundary-from"], {"action": "append", "default": None, "dest": "boundary_from",
                               "help": "a knowledge page the boundary of the held-out was read from; repeatable. Only knowledge is "
                                       "read before data is held out, never data"}),
        (["--held-out-data-path"], {"action": "append", "default": None, "help": "where the held-out data would land if fetched; repeatable"}),
        (["--nothing-held-out"], {"default": None, "help": "the reason nothing can be held out; such an exploratory study hands nothing over"}),
        (["--held-out-data"], {"default": None, "dest": "held_out_data",
                            "help": "the proposal of the held-out data (tools/held_out.py propose) that this start holds out, all of it: its "
                                    "kind, its window, sites or release, its cut-off and its reason. Or --nothing-held-out"}),
        (["--working"], {"default": None, "help": "what will be explored, in words"}),
        (["--working-data"], {"action": "append", "default": None, "dest": "working_data",
                              "help": "a file or a folder outside the exploratory study that holds the data to explore; repeatable. An analysis "
                                      "is given the exploratory study's own files and files in these places, and nothing else"}),
        (["--working-window"], {"default": None, "help": "START:END of the data that will be explored"}),
        (["--time-keys"], {"default": None, "help": "the keys under which a data file carries its times (default: " + ",".join(TIME_KEYS) + ")"}),
        (["--studies"], {"default": None, "help": "the folder of confirmatory studies, where the record is (default: ../../studies from the exploratory study)"}),
        (["--from-own-claim"], {"default": None, "dest": "from_own_claim", "metavar": "ENTRY:CANDIDATE",
                                "help": "the question tests a claim of your own work, confirmed in your library (`sf.py library confirm`): the request "
                                        "and the start record it, and the reviews ask about confirmation bias"}))
    add("fit", cmd_fit, by, (["--file"], {"required": True, "help": "the fit note (YAML): " + ", ".join(sf.FIT_KEYS)}))
    add("promote", cmd_promote, by, (["--analysis"], {"required": True, "help": "the analysis whose script becomes a method, such as A-002"}),
        (["--name"], {"required": True, "help": "the method's name: lower-case letters, digits and hyphens"}),
        (["--readme"], {"required": True, "help": "the README you wrote: " + ", ".join(README_PARTS)}),
        (["--methods"], {"required": True, "help": "the methods folder of the repository, such as methods"}),
        (["--from-library"], {"default": None, "dest": "from_library", "metavar": "ENTRY[:CANDIDATE]",
                              "help": "the script is the code of a work in your library (a method of your own work, confirmed): method.json and "
                                      "the README record where it came from; the simulation study is the same as any method's"}))
    add("known", cmd_known, by, (["--wiki", "--bundle"], {"dest": "bundle", "action": "append", "default": None,
                                                         "help": "a wiki: a directory of Markdown pages; repeatable"}),
        (["--factory"], {"default": None, "help": "a factory: every knowledge base it declares, each recorded with its commit"}),
        (["--drafts"], {"action": "append", "default": None, "help": "a queue of drafted pages, listed as drafts; repeatable"}),
        (["--question"], {"default": None}), (["--tag"], {"action": "append", "default": None}))
    add("read", cmd_read, by, (["--concept"], {"required": True, "help": "the page: the path `known` printed for it, its path below the wiki, or the file"}),
        (["--takes"], {"required": True, "help": "what this concept rules in, rules out or warns about, for this question"}),
        (["--depth"], {"default": "whole", "help": "whole (the default) or skimmed: a page that came in on a stray word may be skimmed, and the preliminary result says so"}))
    analysis = add("run", cmd_run, by, (["--why"], {"required": True, "help": "what this analysis is trying to find out"}),
               (["--also-reads"], {"action": "append", "default": None, "dest": "also_reads",
                                   "help": "a file the script reads without the command naming it (a helper it imports, a "
                                           "settings file); repeatable. It is read by the sandbox, put in the analysis's scratch "
                                           "folder and pinned by checksum like a named file"}),
               (["--export"], {"default": None, "help": "html: for a marimo notebook, its page exported after the run, inside the sandbox, "
                                                        "kept as a figure by checksum"}))
    analysis.add_argument("argv", nargs=argparse.REMAINDER, help="-- LAUNCHER SCRIPT [arguments]")
    add("recheck", cmd_recheck, (["--analysis"], {"required": True, "help": "the look to run again, such as A-003"}),
        (["--variant"], {"default": None, "help": "a script of the reviewer's own in review/, run in the analysis's place on the same files, "
                                                  "in its scratch folder; logged nowhere, and listed in the review"}))
    add("choice", cmd_choice, by, (["--choice"], {"required": True}), (["--alternative"], {"action": "append", "default": None}),
        (["--rests-on"], {"required": True, "dest": "rests_on"}), (["--analysis"], {"default": None}))
    add("note", cmd_note, by, *sf.NOTE_OPTIONS)
    add("preliminary-result", cmd_preliminary_result, by, (["--file"], {"required": True, "help": "the preliminary result file (YAML)"}))
    add("correct", cmd_correct, by, (["--old"], {"required": True, "help": "the words as they stand in the preliminary result, exactly once"}),
        (["--new"], {"required": True, "help": "the words to put in their place; the numbers in them are the same"}),
        (["--why"], {"required": True, "help": "why the old words were wrong"}),
        (["--minor"], {"default": None, "help": "REVIEW-NNN:POINT: the minor point of the review that stands which this correction takes; it may change "
                                               "a count's wording, or a number the point names as a copying error, and it keeps that review standing"}))
    add("reviewer", cmd_reviewer, by, (["--reviewer"], {"required": True, "help": "the name the review will come under, such as agent:review-01"}))
    add("review", cmd_review, by, (["--verdict"], {"required": True, "help": " or ".join(VERDICTS)}), (["--file"], {"required": True}),
        (["--read-preliminary-result"], {"default": None, "dest": "read_preliminary_result", "help": "the sha256 of the preliminary-result.json the reviewer read; `status` prints it"}))
    add("ask-decision", cmd_ask_decision, by, (["--file"], {"required": True, "help": "the question (YAML): " + ", ".join(QUESTION_KEYS) + ", and `options` if the preliminary result sets some out"}),
        (["--read-preliminary-result"], {"required": True, "dest": "read_preliminary_result", "help": "the sha256 of the preliminary-result.json the question is about"}))
    add("decision", cmd_decision, by, (["--answer"], {"default": None, "help": ", ".join(DECISION_ANSWERS)}),
        (["--direction"], {"default": None, "help": "for try-something-else: the direction, in words"}),
        (["--reason"], {"default": None, "help": "for not-worth-testing: why, in words"}),
        (["--expertise"], {"default": None, "help": "for needs-an-expert: the kind of expertise wanted"}),
        (["--read-preliminary-result"], {"default": None, "dest": "read_preliminary_result", "help": "the sha256 of the preliminary-result.json you read; `status` prints it"}),
        (["--local-practice"], {"action": "store_true", "dest": "local_practice",
                                "help": "typed at a command line, for trying the tools: the decision says it is practice"}), factory)
    add("told-the-agent", cmd_told_the_agent, by,
        (["--about"], {"default": "decision", "help": "what the person told the agent: decision (the default), end-reviews (they end the "
                                                     "review rounds; the preliminary result goes to the decision with the last review's open points), "
                                                     "judgement-call (their answer to a question put with ask-the-scientist), or early-answer "
                                                     "(their answer to a question asked before any choice is written down, such as "
                                                     "what difference would matter; with --question)"}),
        (["--answer"], {"default": None, "help": "for the decision: " + ", ".join(DECISION_ANSWERS)}),
        (["--call"], {"default": None, "help": "for judgement-call: the call answered, such as CALL-001"}),
        (["--question"], {"default": None, "help": "for early-answer: the question the agent asked, in plain words, as it was put"}),
        (["--chose"], {"default": None, "help": "for judgement-call: the option the person chose, in their words (optional)"}),
        (["--told-by"], {"required": True, "dest": "told_by", "help": "the person's name or login in words, as they gave it; checked by nothing"}),
        (["--in-words"], {"required": True, "dest": "in_words", "help": "what the person said, in their own words, as they said it"}),
        (["--direction"], {"default": None, "help": "for try-something-else: the direction, in the person's words"}),
        (["--reason"], {"default": None, "help": "for not-worth-testing: why, in the person's words"}),
        (["--expertise"], {"default": None, "help": "for needs-an-expert: the kind of expertise wanted"}),
        (["--read-preliminary-result"], {"default": None, "dest": "read_preliminary_result", "help": "for the decision and end-reviews: the sha256 of the preliminary-result.json the "
                                                                         "person read; `status` prints it"}), factory)
    add("ask-the-scientist", cmd_ask_the_scientist, by, (["--file"], {"required": True, "help": "the judgement call (YAML): " + ", ".join(CALL_KEYS)}))
    add("end", cmd_end, by, (["--outcome"], {"required": True, "help": ", ".join(OUTCOMES)}), (["--summary"], {"required": True}),
        (["--file"], {"default": None}))
    add("hand-over", cmd_hand_over, by, (["--study-id"], {"required": True, "dest": "study_id"}),
        (["--local-practice"], {"action": "store_true", "dest": "local_practice",
                                "help": "hand over on a decision that was typed (practice); the request and the registration say so"}))
    add("check-study", cmd_check_study, (["--study"], {"required": True}))
    add("curation-list", cmd_curation_list)
    add("resolve", cmd_resolve, by, *sf.RESOLVE_OPTIONS)
    add("status", cmd_status, (["--json"], {"action": "store_true", "help": "the JSON, also at a terminal (it is the output wherever stdout is not a terminal)"}))
    add("trail", cmd_trail, (["--json"], {"action": "store_true", "help": "the JSON, also at a terminal (it is the output wherever stdout is not a terminal)"}))
    add("check-log", cmd_check_log, (["--anchor"], {"action": "append", "default": None, "help": "SEQ:HASH posted outside the workspace; repeatable"}))
    add("fingerprint", cmd_fingerprint)
    add("contribution", cmd_contribution, (["--print-only"], {"action": "store_true", "dest": "print_only",
                                                            "help": "print the statement and write no file"}))
    sub.add_parser("selftest", allow_abbrev=False)
    return ap


def main() -> int:
    a = build_parser().parse_args()
    try:
        sf.refuse_dirty_environment()
        sf.refuse_inside_an_analysis()
        if a.cmd == "selftest":
            return selftest()
        sf.LIVE = {}  # this command asks the platform about each decision once
        x = Exploration(a.exploration)
        x.model = getattr(a, "model", None)
        if str(getattr(a, "by", "")).startswith("agent:") and not x.model:
            raise Refused(sf.NO_MODEL)  # said before anything is run or written
        x.cost = sf.parse_cost(getattr(a, "cost", None))
        if x.cost and not str(getattr(a, "by", "")).startswith("agent:"):
            raise Refused("--cost is declared for an agent's event, beside its model")
        a.fn(x, a)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as e:
        print("REFUSED: a file in the exploratory study is malformed or missing, and the tool could not read it. Run check-log to "
              f"find which (for whoever maintains the tool: {type(e).__name__}: {e})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
