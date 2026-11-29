#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml", "duckdb"]
# ///
"""explore: the exploring tool. It keeps the exploration log and holds the fence.

Exploring is looking at data to find out what is there. This tool does not
slow that down and holds no opinion about what is found. It runs no language
model. It makes five things true, whoever or whatever is exploring:

  1. Data is set aside first. `start` records what will not be looked at
     (a window, sites, a release) before anything is looked at, and writes
     it to the record a later confirming study respects: the record of what
     has been opened, beside the studies (openings.jsonl), which the study
     tool reads. The data that will be explored is written there too, as
     explored, so the study tool treats it as already seen.
  2. Every look is logged: what was run, on which data by checksum, and
     what came out, in a log that is only ever added to and is chained by
     hash like the study log (the same code: this tool imports sf.py,
     which sits beside it in tools/).
     A look that names what was set aside, or names anything in a way the
     tool cannot confine, is refused, and the refusal is logged. A look runs
     in a scratch folder that holds only what its command names.
  3. Choices are recorded with their alternatives and what they rest on,
     and the log keeps when: the lead sets every choice beside the looks
     that had already run when it was written down, so a choice logged
     after the looks it governs reads as one.
  4. It ends in a lead, a note, a method or a stop. A lead says what looks
     true, how it was found, how many things were tried (counted from the
     log, not remembered), which choices would change it, and a proposed
     plan for a confirming study. A lead that quotes a decimal number that
     none of the looks it cites printed, as a whole number and not as part
     of a longer one, and that no knowledge page recorded as read holds,
     is refused. `hand-over` writes what `sf.py start` needs, and
     `check-study` refuses a study whose held-out data is not inside what
     was set aside or touches what was explored.
  5. Everything it writes says "exploring" on it. There is no command here
     that signs anything, and a lead is never a finding.

The order of work the tool holds. Before the start, only knowledge is
read (`knowledge.py about`, which reads pages and never data), so that the
boundary of what is set aside comes from a page and not from a guess.
`start` sets data aside. `known` and `read` then write into the log what
was listed and read; the first look is refused until they have. Looks,
choices and notes follow in any order. `reviewer` names who will review,
and is run by whoever coordinates, not by whoever explores. `lead` records
a lead, and is refused until a reviewer is named; the named reviewer
reviews it; a revised lead, and a lead corrected after its review, is
reviewed again. `end` as a lead is refused until the lead as it stands has
been reviewed, and `resolve` (the
curating agent's) is refused until the exploration has ended. Logs
written before the tool held this order still check out; `check-log` says
in a remark where an old log departs from it.

An exploration is one directory: exploration-log.jsonl, set-aside.json,
request.md, the scripts of its looks, receipts/, figures/, notes/, review/
(where the review agent writes), verdicts/ (the tool's copy of each
review, which is the record), the lead, and hand-over/. By convention explorations sit in `explorations/`
beside `studies/`, and the record is `studies/openings.jsonl`.

Commands.

  start          set data aside, bind the request, write the record
  fit            the coordinating agent's fit note at intake, before the first
                 look: how well the question suits agents, a verdict, and what
                 it needs from a person; advice that blocks nothing
  known          list the knowledge that bears on the question (calls
                 knowledge.py) and log what was listed; the first look is
                 refused until this has run
  read           say which concepts were read and what each changes
  look           run one script on working data; logged with checksums
  session        a notebook session: marimo's editor inside the fence on declared
                 working data; logs the start, each saved version and the end.
                 Nothing a session shows is quotable until the notebook runs
                 as a look
  recheck        run a logged look again, on the same files by checksum, and
                 compare the output; adds nothing to the log (for the
                 review agent), and says what was pinned
  choice         a choice, its alternatives, what it rests on
  note           something missing or wrong in the data or the knowledge
  lead           record the lead from a lead file (YAML)
  correct        replace one phrase in the recorded lead without a new
                 version: no number may change, and the lead shows the
                 old and the new words; a correction made after a review
                 undoes that review
  reviewer       whoever coordinates the work names who will review, before a
                 lead exists; `lead` is refused until this has run
  review         a reviewer named that way, who did none of the exploring,
                 records whether it found holes, in the lead it read, which
                 it names by checksum (--read-lead)
  ask-so-what    an agent drafts the question a person is asked about a
                 reviewed lead: what it shows, why it might matter, what would
                 make it unremarkable
  so-what        a person's answer to the reviewed lead: worth-confirming,
                 try-instead (a direction), not-interesting (a reason; the
                 exploration ends as a lead noted) or needs-an-expert (which
                 kind). Typed it is practice; on the platform it is a person's
                 comment on the tracking issue, recorded by the job that
                 follows it (--record-comment, under platform:github)
  verify-so-what ask the platform about each so what that was a comment
  end            ended as a lead, a note, a method or a stop; as a lead only
                 after a person said the reviewed lead is worth confirming
  hand-over      what `sf.py start` needs, for a confirming study
  check-study    a study started from the lead keeps the fence
  curation-list  open notes, for the curating agent
  resolve        a note is drafted, linked or declined
  status         where the exploration stands and who is next
  check-log      everything re-checked from the files
  fingerprint    the log's fingerprint, to post outside the workspace
  promote        a look's script that proved useful becomes a method under
                 methods/<name>/: the script, the exploration's runs of it as
                 known-answer cases, the agent's README, a test file, and
                 where it came from; a change to the factory
  contribution   who did each step, from the log: a paragraph for a paper,
                 and what the log cannot show
  selftest       the tool tests itself, attacks included

What a look is. A launcher the study tool knows (`{python}` followed by a
script file, or `uv run` followed by a script file), then the script's own
arguments, exactly as in a plan. A marimo notebook is such a script: run
with `uv run`, top to bottom in the order its cells depend on each other,
its printed output the look's (`--export html` keeps its page as a figure,
exported after the run in the same folder and fence). A Jupyter notebook
(`uv run looks/NAME.ipynb`) is stripped of its outputs in place, converted
beside itself with `marimo convert` inside the fence, and the conversion
is the look. Paths in the command are read from the
exploration directory. The script does not run there. It runs in a scratch
folder made for that one look, which holds the script and the files the
command names (a file from outside the exploration is put under `outside/`
and the word that named it is rewritten) and the files given with
`--also-reads`, and nothing else: not the log, not the request, not a
neighbour of the script. `uv run` does not run the launcher beside the
script: before the look starts, uv builds a throwaway environment from the
script's own inline dependencies, from wheels only, and the script is
started with that environment's interpreter (tools/fence.py). What the
script prints is the look's output, kept by checksum; what it writes to
standard error is kept beside it and is not part of what a recheck
compares. What it writes in its folder is brought back into the
exploration, except into the places the tool or a reviewer keeps
(receipts/, verdicts/, review/, notes/, leads/, hand-over/, the log, the
lead), and except a link, which is not followed. A picture it writes into
`figures/` (.svg, .png, .pdf, .jpg) is a figure of that look: the receipt
lists it by checksum and a lead may show it. A line `comparisons: N` in the
output says how many fits or cuts the look held.

What the lead's number check covers. Numbers in the lead's own words (not
in the proposed plan, whose numbers are proposals), in these forms: 7.7777,
.8888, 8,8888, 8.888e0, 88888e-4, with a gap before the point or after it,
with a letter or a unit glued on, with a look-alike of the point (a middle
dot, an Arabic decimal mark, a full-width digit), and as a division by a
power of ten (77777/10000); and a whole number given as a share (105
percent, 105%). Each must be printed, digit for digit, whole and in that
form, by a look the lead cites, or stand in a page that was recorded as
read and lies in a wiki `known` listed. A page the explorer or any role
could have written (in the exploration, in a role's own place, in a queue
of drafts, in a study's folder, even inside a listed wiki) backs nothing.
Other whole numbers, other fractions, and numbers written out in words are
not checked: the list above is the whole of what is read.

What keeps set-aside data out of a look, in four layers, and what does not.

  What a look can be given at all. A look is given the exploration's own
  files and files in the places the exploration declared as working data
  when it started (`start --working-data`), and nothing else. A file that
  is in neither is refused whatever it holds. The declaration is the first
  event of the log, a place that is or holds a set-aside path cannot be
  declared, and the lead and the hand-over show what was declared. This,
  and not the reading of what a file holds, is the defence: data nobody
  declared as working data is not there to be named.

  Before a look runs, the tool also reads every word of the command and
  every file the look would be given: a second line, for set-aside data
  that got into the working data by mistake. It refuses a word that is a
  set-aside path, site or release, or a date inside the set-aside window;
  a site is matched the ways people write it (`USGS-06935965` set aside
  also refuses the bare `06935965`). A script or text file that names any
  of those things is refused, and so is a JSON data file whose `window`, or
  whose times, fall inside the set-aside window. Dates are read in these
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
  into one word, and a path that leaves the exploration and is not an
  existing file.

  While it runs, the script is in the scratch folder described above, with
  an environment the tool builds: a fixed short list, and nothing of the
  caller's (no UV_ variable, no certificate setting, no cache folder), so
  no variable can hand it a path or widen what it may open. On Linux with
  Landlock (kernel 5.13 or later) the kernel keeps the script, and every
  process it starts, from opening anything but that folder, the system's
  own folders and its interpreter, and from writing anywhere but that
  folder. The fence is tried before the script starts: a file put outside
  for the purpose, the exploration, its log, this tool and every set-aside
  path must be unreadable, and the tool's own environment and folder
  unwritable. The receipt records that trial and what the script could
  read and write: `kernel`, or `scratch-only` with the reason. On a
  machine that has Landlock, a fence that cannot be put up or does not
  hold is a refusal, never a look that runs without it. The exploration
  log is held for as long as the script runs; the study tool, this tool
  and the knowledge tool refuse a command with a running look or a plan's
  step anywhere above it; and the script's keeper ends whatever it left
  running before the look is logged.

  After it has run, the tool reads what the look printed and every file it
  left, the same way. Output or a file that crosses the fence spoils the
  exploration (no lead and no hand-over can come from it), and that output
  is withheld: it is neither kept nor shown. A change to the exploration
  itself made from inside the script, the log included, spoils it too, and
  the log is put back as it stood.

  What it cannot do, said plainly. One user on one machine cannot be fenced
  from their own files by a program they run. Where there is no kernel
  fence (macOS, Windows, an old kernel) a script can open and write any
  path its user can, the tools and the environments they run from
  included; the tool compares those before and after each such look and
  spoils the exploration when they changed, which catches a careless script
  and not a careful one, and it catches set-aside data only when a date or
  a name comes back in the output: a script that prints a mean of set-aside
  rows and no date is not caught. `status`, the lead and the hand-over say
  how many looks ran that way. With the kernel fence, the script can still
  use the network, read what is kept in the system's folders (/etc, /usr),
  leave a file in shared memory (/dev/shm, which Python's multiprocessing
  needs; the receipt lists what appeared there), and ask a service that
  listens on a socket file to act for it. Data in the declared working
  places under a date spelling the list above does not name is not caught
  by the second line. A site under a wholly different name is not matched.
  And nothing here sees a look made outside the tool. Against all of that
  the barrier is instruction and the log. Names of who did what are typed,
  not proven, as in the study tool: the rule that a review comes from a
  reviewer named before the lead existed stops a name invented at the
  review, not a person or a process that types two names. A review names
  the lead the reviewer read by its checksum (`--read-lead`), so a verdict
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
import secrets  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import socket  # noqa: E402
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


sf = _load("sf", HERE / "sf.py")  # the log chain, the record of what has been opened, the launcher rule
Refused = sf.Refused

WAY = "exploring"
LEAD_STATUS = "a lead, not a finding: found by exploring, tested on nothing, and it cannot be signed"
BANNER = ("**Exploring.** This is a lead, not a finding. It was found by looking at data, every choice in it was made "
          "after looking, and it has been tested on nothing. It cannot be signed. To become a finding it goes through "
          "a confirming study on the data that was set aside.")
HOW = {  # the ways to hold data out (docs/HOW-IT-WORKS.md lists them), and what each has to name
    "a later period": "window",
    "a period of contrasting conditions": "window",
    "sites never opened": "sites",
    "a new release": "releases",
    "a different instrument or record": "releases",
    "forecasts scored later": "window",
    "a random set aside": "sites",   # drawn by tools/fresh_data.py, never chosen: `start` needs the proposal (`--fresh-data`)
}
OPEN_END = "9999-12-31"
TOOLS = ("sf.py", "explore.py", "knowledge.py", "system_trial.py")  # a look does not run these
TIME_KEYS = ("time", "t", "date", "datetime", "timestamp")
DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
# The second line of the fence reads dates out of text. It is not the defence (a look is given only the exploration's
# own files and the working data declared at its start); it catches set-aside data that got into those by mistake.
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
NOTE_KINDS = ("missing", "wrong", "stale", "contradiction", "method", "dead-end")
OUTCOMES = ("lead", "note", "method", "stop", "lead-noted")  # lead-noted: a person said the reviewed lead is not interesting; not a failure
SO_WHAT = ("worth-confirming", "try-instead", "not-interesting", "needs-an-expert")  # a person's answer to a reviewed lead
SO_WHAT_NEEDS = {"try-instead": "direction", "not-interesting": "reason", "needs-an-expert": "expertise"}  # what each answer says in words
COMMENT = "comment"  # the route of a so what on the platform: a person's comment on the tracking issue, recorded by the workflow
COMMENT_FOUND = "comment recorded, person not verified"  # what the job that recorded it was handed: all a clone can show
SO_WHAT_STANDINGS = (sf.PRACTICE, COMMENT_FOUND, sf.VERIFIED)
QUESTION_KEYS = ("what_the_lead_shows", "why_it_might_matter", "what_would_make_it_unremarkable")
QUESTION_OPTIONAL = ("options",)  # the ways on the lead sets out for the person, none chosen
VERDICTS = ("holes-found", "no-holes-found")
DISPOSITIONS = ("drafted", "linked", "declined")
FIGURES = (".svg", ".png", ".pdf", ".jpg", ".jpeg")  # what a look may leave in figures/ as a picture
# Notebooks. A marimo notebook is a Python file that runs as a script; the tool names this marimo when it converts a Jupyter
# notebook and when it makes a new notebook for a session, so that what it writes is the same on every machine.
MARIMO = "marimo==0.26.0"
MARIMO_CACHE = "__marimo__"  # where marimo keeps a notebook's outputs beside it; never kept in an exploration
PAGE = ".html"               # a notebook's exported page: a figure a person opens in a browser, kept by checksum
# A notebook's exported page is a second run of the notebook (marimo runs its cells again to draw the page, with
# `mo.running_in_notebook()` true), after the look, in the same folder and fence. It can show what the look never printed, so
# it is a figure to look at and never a source of numbers: only the look's printed output is quotable (A5-07).
SECOND_RUN = ("a second run of the notebook, as marimo draws its page, after the look and in the same folder and fence: it may show "
              "what the look never printed, so nothing on it is quotable; the look's numbers are what it printed")
NEW_NOTEBOOK = (f'# /// script\n# requires-python = ">=3.11"\n# dependencies = ["{MARIMO}"]\n# ///\nimport marimo\n\n'
                'app = marimo.App()\n\n\n@app.cell\ndef _():\n    import marimo as mo\n    return (mo,)\n\n\n'
                'if __name__ == "__main__":\n    app.run()\n')
ID_PREFIX = re.compile(r"^[A-Za-z]{2,10}[-_:]")      # the agency in front of a site number (USGS-, usgs:)
COMPARISONS = re.compile(r"^comparisons:\s*(\d+)\s*$", re.I | re.M)
DEPTHS = ("whole", "skimmed")
NOT_THE_WORK = ("review.verdict", "note.resolved", "handed.over", "reviewer.named", "so-what.asked", "so-what.recorded", "so-what.verification",
                "fit.noted")  # kinds that do not make their actor part of the exploring
# A look runs in a scratch folder of its own, which holds its script and the files its command names and nothing else.
PATTERN = set("*?[]{}")  # what a script could expand into names the tool never read
JOINS = re.compile(r"[,:;@|]")  # what joins several paths into one word, or hides one behind a sign
KEPT_FILES = ("exploration-log.jsonl", "set-aside.json", "request.md", "lead.json", "lead.md", "curation-list.json", "contribution.md", "contribution.json")
KEPT_PLACES = ("receipts", "verdicts", "notes", "leads", "hand-over", "review", "outside", "so-what", "sessions")  # where a look leaves nothing
PLACES_OF_THE_LAUNCHER = ("UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR", "UV_TOOL_DIR", "UV_TOOL_BIN_DIR", "UV_PYTHON_BIN_DIR",
                          "UV_CONFIG_FILE", "UV_PYTHON", "UV_INSTALL_DIR")  # variables whose whole purpose is to name a path
SYSTEM_FOLDERS = ("/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/libx32", "/etc", "/opt", "/nix", "/proc", "/sys",
                  "/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", "/dev/tty", "/run/systemd/resolve")
CONFINED_BY_THE_KERNEL = "kernel"   # Landlock was applied and tried: the script could open the system's folders, its interpreter and its scratch folder, nothing else
SCRATCH_ONLY = "scratch-only"       # no kernel fence here: the script ran in a scratch folder and could still open a path it built itself
AFTER_END = ("note.resolved", "handed.over", "review.verdict", "so-what.verification", "method.promoted")
LEAD_KEYS = ("summary", "what_looks_true", "how_it_was_found", "evidence", "choices_that_would_change_it", "choices_that_would_not",
             "pitfalls", "proposed_plan")
SUMMARY_KEYS = ("looks_true", "how_strong", "cannot_settle")  # the lead in a minute, at the top of lead.md, for the person's so what
SUMMARY_WORDS = 150
LEAD_OPTIONAL = ("what_does_not_hold", "open_explanations", "figures")
# words that mislead the person the lead is for, and what to write in their place
MISLEADING = (
    (re.compile(r"\bsampling intervals?\b", re.I),
     "`sampling interval` reads as the time between samples; write `confidence interval` and say which model it comes from"),
    (re.compile(r"\bunflagged\b|\bwithout a flag\b|\bnot flagged(?=\s*(?:[,.;:)]|$))", re.I),
     "`unflagged` and `not flagged` read as fully clean; say the flag's value (for example `reach_q equal to 1`), and if no "
     "observation in the record is at the flag's clean value, say that"),
)
PLAN_STUB_KEYS = ("question", "quantity_estimated", "difference_that_matters", "rule_sketch")


class Exploration(sf.Study):
    """An exploration is a directory with a log, like a study; the log is the study tool's chain under another name."""

    def __init__(self, d):
        super().__init__(d)
        self.log = self.d / "exploration-log.jsonl"
        self.set_aside_path = self.d / "set-aside.json"

    @contextlib.contextmanager
    def held(self):
        """The exploration log, held for one writer. A look holds it for as long as its script runs, so a command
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
                    raise Refused("the exploration log is held: a look is running in this exploration, and no command writes "
                                  "to the exploration until it has ended. A look does not call the tools")
            yield f

    def add(self, actor: str, kind: str, data: dict) -> dict:
        self.check_actor(actor)
        if sf.PLATFORM_ACTOR.fullmatch(actor or "") and kind not in ("so-what.recorded", "so-what.verification") and not (
                kind == "exploration.ended" and data.get("outcome") == "lead-noted"):
            raise Refused("an actor `platform:<host>` writes one thing into an exploration: a person's so what that was a comment on the "
                          "platform, recorded by the job that follows the comment (`so-what --record-comment`), and the platform's answer "
                          "about it (`verify-so-what`). Everything else is written by human:<id> or agent:<id>")
        with self.held() as f:
            ev = self.read_held(f)
            if any(e["kind"] == "exploration.ended" for e in ev) and kind not in AFTER_END:
                raise Refused("this exploration has ended; a new question is a new exploration that cites it")
            return self._append(f, actor, kind, {"way": WAY, **data})

    def started(self) -> dict:
        ev = self.events()
        if not ev or ev[0]["kind"] != "exploration.started":
            raise Refused("this exploration is not started: `start` sets data aside before anything is looked at")
        return ev[0]

    def set_aside(self) -> dict:
        return self.started()["data"]["set_aside"]

    def record(self) -> Path:
        """The record of what has been opened that this exploration wrote to, beside the studies."""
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
    """Every window this exploration must not look into: its own, and those other explorations set aside for the same subject."""
    return [w for w in [sa.get("window")] + list(sa.get("also_set_aside") or []) if w]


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


_part("dates")  # tools/parts/explore/dates.py: the one reader of the dates of a data file's rows, and the fence's reading of text, JSON and Parquet


_part("looks")  # tools/parts/explore/looks.py: a look run in a scratch folder of its own, and notebooks (marimo, Jupyter)


# ---- commands -----------------------------------------------------------
def cmd_start(x: Exploration, a) -> None:
    if x.log.exists():
        raise Refused("this exploration is already started")
    if not str(a.question).strip().endswith("?"):
        raise Refused("the question is not a question: `--question` is one sentence ending in a question mark")
    x.check_actor(a.by)
    how = a.how
    if how not in HOW and not a.nothing_set_aside:
        raise Refused(f"`--how` says how the data is held out, one of: {', '.join(HOW)}")
    window, working = parse_window(a.set_aside_window), parse_window(a.working_window)
    sites = [s.strip() for s in (a.set_aside_sites or "").split(",") if s.strip()]
    releases = [s.strip() for s in (a.set_aside_release or []) if s.strip()]
    subject = parse_subject(a.subject)
    if a.nothing_set_aside:
        if window or sites or releases:
            raise Refused("`--nothing-set-aside` and something set aside are both given; choose one")
        how = "nothing"
    else:
        need = HOW[how]
        if not {"window": window, "sites": sites, "releases": releases}[need]:
            raise Refused(f"holding out {how} names {'a window (--set-aside-window START:END)' if need == 'window' else 'the sites (--set-aside-sites a,b)' if need == 'sites' else 'the release or record (--set-aside-release NAME)'}"
                          ": nothing is looked at until what is set aside is written down")
        if not str(a.why or "").strip():
            raise Refused("`--why` says why this is the data to set aside; it goes into the later plan")
        if how == "a random set aside" and not getattr(a, "fresh_data", None):
            raise Refused("a random set aside is drawn by `tools/fresh_data.py propose --kind random`, never chosen by anybody: name its "
                          "proposal with `--fresh-data`, and set aside exactly the members it drew")
    if window and working and sf.windows_overlap(core(working), core(window)):
        raise Refused("the working window and the set-aside window overlap: data that is explored cannot also be held out")
    cut = str(getattr(a, "release_cut_off", None) or "").strip() or None
    if cut and how != "a new release":
        raise Refused("`--release-cut-off` is the last date of the data as it stands before a new release; it goes with `--how \"a new release\"`")
    if cut and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cut):
        raise Refused("`--release-cut-off` is a date, YYYY-MM-DD")
    studies_here = Path(os.path.abspath(a.studies)) if a.studies else x.d.parent.parent / "studies"
    fresh, prop = None, None
    if getattr(a, "fresh_data", None):
        if a.nothing_set_aside:
            raise Refused("`--fresh-data` names what is set aside, and `--nothing-set-aside` says nothing is; choose one")
        fpath = Path(os.path.abspath(a.fresh_data))
        prop, wrong = fresh_data_problems(fpath, studies_here, how, window, sites, releases)
        if not wrong and prop and prop["kind"] == "next-release":
            fixed = (prop.get("rule") or {}).get("cut_off")
            if cut and fixed and cut != fixed:
                wrong.append(f"the cut-off given ({cut}) is not the one the proposal fixed ({fixed})")
            cut = cut or fixed
        if wrong:
            raise Refused("the proposal of the fresh data does not match this start: " + "; ".join(wrong) + ". Nothing was started")
        fresh = {"file": str(fpath), "sha256": sf.sha_file(fpath), "kind": prop["kind"], "kind_in_words": prop["kind_in_words"],
                 "proposed_by": (prop.get("proposed") or {}).get("by"), "proposed_at": (prop.get("proposed") or {}).get("at"),
                 "seed_sha256": (prop.get("draw") or {}).get("seed_sha256")}
    stac_bound = None
    if prop and prop.get("stac"):  # the Items the proposal bound, by the checksums of their files: what the fence checks a look against
        stx = prop["stac"]
        sums = lambda its: {v["sha256"]: i["id"] for i in its or [] for v in (i.get("assets") or {}).values() if v.get("sha256")}  # noqa: E731
        stac_bound = {"collection": stx.get("collection"), "query": stx.get("query"), "fresh": sums(stx.get("items")),
                      "working": {k: v for k, v in sums(stx.get("working_items")).items() if k not in sums(stx.get("items"))}}
    if how == "a new release" and not cut:
        raise Refused("a new release set aside binds the data as it stands: give the last date of the working data before the release "
                      "(`--release-cut-off YYYY-MM-DD`, or a proposal that fixes it). A release that arrives as new rows of the same "
                      "file carries no mark of its own, so without a cut-off nothing in the file would be set aside")
    if cut and working and working["end"] > cut:
        raise Refused(f"the working window runs to {working['end']}, past the cut-off of the release ({cut}): what is explored is the data as it stands")
    request = Path(a.request).resolve() if a.request else None
    if request is None or not request.is_file():
        raise Refused("`--request` names the request this exploration answers, in the scientist's own words; it is bound by checksum")
    studies = Path(os.path.abspath(a.studies)) if a.studies else x.d.parent.parent / "studies"
    if studies.resolve() != (x.d.parent.parent / "studies").resolve():
        raise Refused(f"`--studies {a.studies}` names a record other than the workspace's own ({x.d.parent.parent / 'studies'}): what an "
                      "exploration explored and set aside goes on the record the studies of the workspace read, so a record of the "
                      "caller's choosing would hide it from them (A4-09). Nothing was started")
    if (studies / x.d.name).exists():
        raise Refused(f"a study directory named {x.d.name} exists beside the record; an exploration and a study do not share a name")
    record = studies / "openings.jsonl"
    key = subject_key(subject)
    for ln in record_lines(record):  # what was already opened or explored cannot be set aside now
        if ln.get("key") == key and window and sf.windows_overlap(ln.get("window"), core(window)):
            raise Refused(f"the record of what has been opened says this subject and an overlapping window were already "
                          f"{'explored' if ln.get('kind') == 'explored' else 'opened'} by {ln.get('study')}: data that has been "
                          "looked at cannot be set aside")
    others = []
    for ln in record_lines(record):  # what another exploration set aside for this subject is fenced here too
        if ln.get("kind") == "set-aside" and ln.get("subject") == key and (ln.get("set_aside") or {}).get("window"):
            w = ln["set_aside"]["window"]
            if working and sf.windows_overlap(core(working), core(w)):
                raise Refused(f"{ln.get('exploration')} set aside {w['start']} to {'onward' if w.get('open_ended') else w['end']} for this subject, and "
                              "the working window given here reaches into it: what one exploration set aside, another does not explore")
            if w != window and w not in others:
                others.append(w)
        if ln.get("kind") == "set-aside" and ln.get("subject") == key and (ln.get("set_aside") or {}).get("cut_off"):
            c = ln["set_aside"]["cut_off"]
            if working and working["end"] > c:
                raise Refused(f"{ln.get('exploration')} set aside the release after {c} for this subject, and the working window given here "
                              "runs past it: what one exploration set aside, another does not explore")
    paths = [os.path.abspath(p) for p in a.set_aside_path or []]
    places = []  # where the working data is, outside the exploration: the only outside files a look may be given
    for given in getattr(a, "working_data", None) or []:
        q = Path(os.path.abspath(given)).resolve()
        if not q.exists():
            raise Refused(f"`--working-data {given}` names nothing that exists: it is the file or the folder that holds the data to explore")
        if x.d.resolve().is_relative_to(q) or studies.resolve().is_relative_to(q) or q.is_relative_to(studies.resolve()):
            raise Refused(f"`--working-data {given}` holds the exploration itself or the studies: name the folder or the file the "
                          "working data is in, and nothing wider")
        if any(Path(p).resolve() == q or Path(p).resolve().is_relative_to(q) or q.is_relative_to(Path(p).resolve()) for p in paths):
            raise Refused(f"`--working-data {given}` is, holds or lies in a set-aside path: data that is set aside is not working data")
        places.append(os.path.relpath(q, x.d.resolve()))
    mine = bound_files([Path(os.path.normpath(x.d.resolve() / q)) for q in places]) if places else []
    for ln in record_lines(record):  # a release another exploration set aside is bound to the data, whatever the subject is called
        c = (ln.get("set_aside") or {}).get("cut_off") if ln.get("kind") == "set-aside" else None
        if not c:
            continue
        theirs = {str(Path(q)) for q in ln.get("working_files") or []}
        if ln.get("subject") != key and not any(str(f) in theirs for f, _sha in mine):
            continue
        for f, _sha in mine:
            later, undated = release_problems_in_file(f, c)
            if later or undated:
                raise Refused(f"{ln.get('exploration')} set aside the release after {c} of this data, and {f.name} holds "
                              + (f"dates past it ({', '.join(later[:3])})" if later else f"{len(undated)} row(s) the tool cannot date")
                              + ": what one exploration set aside, another does not explore, with or without a working window. Nothing was started")
    present = [p for p in paths if Path(p).exists()]
    if present:
        raise Refused(f"set-aside data is already here ({present[0]}); it is set aside before it is fetched, and it is not fetched by an exploration")
    if stac_bound:
        for f, sha in bound_files([Path(os.path.normpath(x.d.resolve() / q)) for q in places]) if places else []:
            if sha in stac_bound["fresh"]:
                raise Refused(f"{f.name}, in the declared working data, is by its checksum the file of the set-aside Item "
                              f"{stac_bound['fresh'][sha]}: data that is set aside is not working data. Nothing was started")
    bound = []
    if cut:  # the data as it stands, bound by checksum: a look given a working file that changed afterwards is refused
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
    pages = []  # what was read before setting aside: knowledge pages only, never data
    for page in getattr(a, "boundary_from", None) or []:
        f = Path(os.path.abspath(page))
        fm = knowledge_tool().front_matter(f)[0] if f.is_file() and f.suffix.lower() == ".md" else None
        if fm is None:
            raise Refused(f"`--boundary-from {page}` is not a knowledge page (a Markdown page with front matter). Before data is set "
                          "aside only knowledge is read, never data: the boundary comes from a page, or it is the widest honest one")
        signed, people = knowledge_tool().signed_by(fm, "")
        pages.append({"path": os.path.relpath(f, x.d), "sha256": sf.sha_file(f), "signed": signed, "signed_by": people})
    gap = None  # data that is neither explored nor set aside: nothing protects it, so say so
    if window and working and working["end"] < window["start"]:
        first = dt.date.fromisoformat(working["end"]) + dt.timedelta(days=1)
        final = dt.date.fromisoformat(window["start"]) - dt.timedelta(days=1)
        if first <= final:
            gap = {"start": first.isoformat(), "end": final.isoformat()}
    sa = {"how": how, "subject": subject, "window": window, "sites": sites, "releases": releases, "paths": paths, "also_set_aside": others,
          "time_keys": [k.strip() for k in (a.time_keys or ",".join(TIME_KEYS)).split(",") if k.strip()],
          "why": a.why or a.nothing_set_aside,
          "working": {"description": a.working, "window": working, "places": places}}
    if gap:
        sa["in_neither"] = gap
    if cut:
        sa["cut_off"], sa["bound"] = cut, bound
    if fresh:
        sa["fresh_data"] = fresh
    if stac_bound:
        sa["stac"] = stac_bound
    if pages:
        sa["boundary_read_from"] = pages
    x.d.mkdir(parents=True, exist_ok=True)
    for sub in ("receipts", "notes", "verdicts", "looks", "review", "figures"):
        (x.d / sub).mkdir(exist_ok=True)
    dest = x.d / "request.md"
    if request != dest:
        if dest.exists() and sf.sha_file(dest) != sf.sha_file(request):
            raise Refused("the exploration already holds a different request.md")
        shutil.copyfile(request, dest)
    rel_record = os.path.relpath(record, x.d)
    e = x.add(a.by, "exploration.started", {
        "id": a.id, "question": a.question, "request": {"file": "request.md", "sha": sf.sha_file(dest)},
        "set_aside": sa, "record": {"path_from_exploration": rel_record}, "tool": sf.sha_file(Path(__file__).resolve())})
    write_json(x.set_aside_path, {"exploration": a.id, "set_aside": sa, "started": f"{e['seq']}:{e['hash']}",
                                  "says": "what this exploration does not look at; a look that names it is refused"})
    studies.mkdir(parents=True, exist_ok=True)
    mark = f"{e['seq']}:{e['hash']}"
    lines = []
    if how != "nothing":
        lines.append({"way": WAY, "kind": "set-aside", "exploration": a.id, "exploration_dir": x.d.name, "subject": key,
                      "set_aside": {"how": how, "window": window, "sites": sites, "releases": releases, **({"cut_off": cut} if cut else {})},
                      **({"working_files": sorted(str(Path(os.path.normpath(x.d.resolve() / b["path"]))) for b in bound)} if cut else {}),
                      "at": e["at"], "started": mark})
    explored = {"way": WAY, "kind": "explored", "study": a.id, "dir": x.d.name, "test": WAY, "key": key,
                "at": e["at"], "started": mark}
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
    print(f"started {a.id} ({WAY}). Set aside: {how}"
          + (f", {'from ' + window['start'] + ' onward' if window.get('open_ended') else window['start'] + ' to ' + window['end']}" if window else "")
          + (f", sites {sites}" if sites else "") + (f", {releases}" if releases else "")
          + (f", after the cut-off {cut}, with {len(bound)} working file(s) bound by checksum" if cut else "")
          + f". Written to {rel_record}. Next: `known` and `read`, then look.")
    if gap:
        print(f"Note: {gap['start']} to {gap['end']} is neither explored nor set aside. Nothing protects it: a later study "
              "cannot hold it out as unseen unless nobody looks at it, and this tool will not stop a look there.")


def knowledge_tool():
    return _load("knowledge", HERE / "knowledge.py")


def fresh_tool():
    return sys.modules.get("fresh_data") or _load("fresh_data", HERE / "fresh_data.py")


def fresh_data_problems(path: Path, studies: Path, how: str, window, sites: list, releases: list) -> tuple:
    """(the proposal, what is wrong): the proposal of the fresh data that this start sets aside is on the record beside
    the studies, checks out (a random draw comes from its seed), and is the same as what the start sets aside."""
    tool = fresh_tool()
    try:
        prop = tool.load(path)
        found = tool.problems(path, studies)
    except tool.Refused as r:
        return None, [str(r)]
    rule, kind = prop.get("rule") or {}, prop["kind"]
    want = {"later-period": "a later period", "another-site": "sites never opened", "next-release": "a new release", "random": "a random set aside"}[kind]
    if how != want:
        found.append(f"the proposal is {prop['kind_in_words']}, which is set aside as `--how \"{want}\"`, not `{how}`")
    elif kind == "later-period" and (not window or window["start"] != rule.get("from")
                                     or (rule.get("until") and window.get("end") != rule["until"]) or (not rule.get("until") and not window.get("open_ended"))):
        found.append(f"the window set aside is not the later period the proposal names ({rule.get('from')} to {rule.get('until') or 'onward'})")
    elif kind == "random":
        found.append("a random set aside is drawn only at the lock of a confirming study, from the merge commit GitHub creates for the lock "
                     "request, so nobody can choose its members; an exploration cannot set aside members not yet drawn. Name the proposal in "
                     "a confirming study's plan (`data.held_out.fresh_data`), or set aside another kind here")
    elif kind == "another-site" and sorted(sites) != sorted(prop["members"]):
        found.append("the sites set aside are not the members the proposal names" + (": a random set aside is drawn by the tool, and "
                     "nobody adds a site to it or takes one out" if kind == "random" else ""))
    elif kind == "next-release" and rule.get("release") not in releases:
        found.append(f"the release set aside is not the one the proposal names ({rule.get('release')})")
    return prop, found


def cmd_known(x: Exploration, a) -> None:
    start = x.started()
    k = knowledge_tool()
    bundles = list(dict.fromkeys([Path(b).resolve() for b in a.bundle or []] + (k.bases_of(Path(a.factory)) if getattr(a, "factory", None) else [])))
    if a.bundle is None and not getattr(a, "factory", None):
        raise Refused("name a wiki (--wiki DIR) or a definition whose knowledge bases are read (--factory DIR)")
    found = k.about(a.question or start["data"]["question"], bundles, [Path(d) for d in a.drafts or []],
                    tags=a.tag or [])
    x.add(a.by, "knowledge.listed", {
        "question": a.question or start["data"]["question"], "bundles": [os.path.relpath(b, x.d) for b in bundles],
        "bases": [{key: info.get(key) for key in ("name", "kind", "reference", "source", "commit", "sha256")}
                  for info in (k.extensions_module().base_info(b) for b in bundles)],
        "drafts": [os.path.relpath(d, x.d) for d in a.drafts or []],
        "concepts": [{k_: c[k_] for k_ in ("path", "sha256", "type", "status", "signed", "signed_by", "why")} for c in found]})
    print(k.render(found))
    print(f"\nlisted {len(found)} concept(s) in the exploration log ({WAY}). Read each one that bears on the question, "
          "then record what it changes with `read --concept <the path as listed above, or the file>`. The first look waits for a `read`.")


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
    # A page the search did not list may be read too (one a listed page leans on, say): it is recorded, and the lead says
    # that the search did not list it, so a reader can see the list was not the whole of the reading.
    listed = any(c.get("sha256") == sha and Path(str(c.get("path"))).name == f.name
                 for e in x.events() if e["kind"] == "knowledge.listed" for c in e["data"].get("concepts") or [])
    roots = [Path(os.path.normpath(x.d / rel)).resolve() for e in x.events() if e["kind"] == "knowledge.listed" for rel in e["data"].get("bundles") or []]
    home = next((r for r in roots if f.resolve().is_relative_to(r)), None)
    base = k.extensions_module().base_info(home) if home else {"name": None, "commit": None}
    x.add(a.by, "knowledge.read", {"path": os.path.relpath(f, x.d), "sha256": sha, "status": k.status_of(fm, _body),
                                   "signed": signed, "signed_by": by, "takes": a.takes, "depth": depth, "listed": listed,
                                   "base": base["name"], "base_commit": base.get("commit")})
    print(f"read: {f.name} ({'signed by ' + ', '.join(by) + ', ' + k.NO_STEWARD_LIST if signed else 'NOT SIGNED, status ' + str(k.status_of(fm, _body))}), "
          f"recorded ({WAY})" + ("" if listed else "; the search did not list it, and the lead will say so"))


def cmd_look(x: Exploration, a) -> None:
    ev = x.events()
    start = x.started()
    sa = start["data"]["set_aside"]
    if breached(ev):
        raise Refused("this exploration is spoiled: set-aside data reached it (see fence.breached in the log). Nothing more is looked at here")
    if not last(ev, "knowledge.listed"):
        raise Refused("nothing has been looked up yet: run `known` first, so the exploring starts from what is already known")
    if not last(ev, "knowledge.read") and any(e["data"]["concepts"] for e in ev if e["kind"] == "knowledge.listed"):
        raise Refused("pages were listed and none is recorded as read: read what is known and record what each page changes "
                      "with `read`, then look. Listing is not reading")
    argv = [str(w) for w in (a.argv[1:] if a.argv and a.argv[0] == "--" else a.argv or [])]
    if not argv:
        raise Refused("a look is `look ... -- LAUNCHER SCRIPT [arguments]`")
    if not str(a.why or "").strip():
        raise Refused("`--why` says what this look is trying to find out; the count of things tried is the count of looks")
    given_as, converted = None, None
    jupyter = 1 if argv[0] == "{python}" else 2 if argv[:2] == ["uv", "run"] else None
    while jupyter is not None and jupyter < len(argv) and argv[jupyter] in sf.UV_RUN_FLAGS:
        jupyter += 1
    if jupyter is not None and jupyter < len(argv) and argv[jupyter].lower().endswith(".ipynb"):
        # a Jupyter notebook in the script's place: stripped of what it carries and converted to a marimo notebook first
        if argv[0] != "uv":
            raise Refused("a Jupyter notebook is given as a look as `uv run looks/NAME.ipynb`, then its own arguments: it is stripped of "
                          "its outputs, converted beside itself to a marimo notebook, and the conversion is run")
        if set_aside_present(sa):
            raise Refused(f"set-aside data is in the workspace ({set_aside_present(sa)[0]}); nothing is converted or run")
        given_as = list(argv)
        argv, converted = convert_jupyter(x, a, sa, argv, jupyter)
    launcher, script = sf.launch(argv)
    if launcher is None:
        raise Refused(f"{script}. A look is {sf.LAUNCHERS}, then the script's own arguments")
    if not (x.d / script).is_file():
        raise Refused(f"the script `{script}` does not exist (paths are read from the exploration directory)")
    if (x.d / script).resolve().parent == HERE and (x.d / script).resolve().name in TOOLS:
        raise Refused(f"`{script}` is a tool of this package, not a look: the study tool, this tool and the knowledge tool are "
                      "called by a role under its own name, never from inside a look")
    here = set_aside_present(sa)
    if here:
        raise Refused(f"set-aside data is in the workspace ({here[0]}); an exploration does not fetch it and does not run beside it")
    notebook = script.endswith(".py") and marimo_notebook((x.d / script).read_text(errors="replace"))
    export = getattr(a, "export", None)
    if export not in (None, "html"):
        raise Refused("`--export` takes one value, html: the notebook's page, exported after the run inside the fence")
    if export and not notebook:
        raise Refused(f"`--export html` is for a marimo notebook, and `{script}` is not one (`import marimo`, `app = marimo.App()`, cells under `@app.cell`)")
    if notebook and not (launcher == "uv run" and declares_marimo((x.d / script).read_text(errors="replace"))):
        raise Refused(f"`{script}` is a marimo notebook: it runs as a look with `uv run`, and its inline dependencies (the `# /// script` "
                      f"block) name marimo, such as \"{MARIMO}\", so that the interpreter the fence prepares has it")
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
            problems.append(f"`--also-reads {w}` does not name one existing file (paths are read from the exploration directory)")
    files = {script: x.d / script, **{c: f for _i, c, f in named}, **{w: x.d / w for w in also if (x.d / w).is_file()}}
    for tok, f in files.items():
        problems += file_problems(f, sa, tok)
    for tok, f in files.items():  # the data a look is given; its own script, a Python file, may be a shared one from elsewhere
        if not (tok == script and script.endswith(".py")):
            problems += [q for q in [place_problem(x, tok, f)] if q]
    problems += cut_off_problems(x, sa, files)
    if problems:
        x.add(a.by, "look.refused", {"argv": argv, "why": a.why, "refused_because": problems})
        raise Refused("this look names what was set aside, or names it in a way the tool cannot confine, so it is not run "
                      "(the refusal is logged): " + "; ".join(problems[:4]))
    # what goes into the scratch folder, and the command as it runs there: a file from outside the exploration is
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
    n = count(ev, "look.run") + 1
    lid = f"LOOK-{n:03d}"
    out_rel, err_rel = f"receipts/{lid}.out.txt", f"receipts/{lid}.err.txt"
    page = f"figures/{Path(script).stem}-{lid}{PAGE}" if export else None
    then = None
    if page:  # the notebook's page, exported after the run in the same folder and fence: it holds only what this look had
        then = ["-m", "marimo", "-q", "-y", "export", "html", argv_as_run[at_script], "-o", page, "--no-sandbox", "-f",
                *(["--", *argv_as_run[at_script + 1:]] if argv_as_run[at_script + 1:] else [])]
    ran = run_in_scratch(x, sa, argv_as_run, argv[:at_script], placed, then=then)
    try:
        code, out, err = ran["code"], ran["out"], ran["err"]
        crossing, wrote, not_kept = [], {}, []
        crossing += text_problems(out, sa, "what the look printed") + text_problems(err, sa, "what the look wrote to standard error")
        exported = ran.get("then")
        if exported:
            crossing += text_problems(exported["out"] or "", sa, "what the export printed") + text_problems(exported["err"] or "", sa, "what the export wrote to standard error")
        withheld = bool(crossing)  # set-aside data that came back in the output is not kept and is not shown to whoever ran the look
        if ran["log_changed"]:
            crossing.append("the exploration log was changed while the look ran, and the tool put it back as it stood: a look does not call the tools")
        if ran["left_alive"]:
            crossing.append(f"the look left {ran['left_alive']} process(es) running that could not be ended")
        if ran["fence"].get("tools_changed"):
            crossing.append("the look ran without a kernel fence, and what the tools run from changed while it ran ("
                            + ", ".join(ran["fence"]["tools_changed"][:5]) + "): look at those files before any tool of this "
                            "package is run again")
        if ran["meddled"]:
            crossing.append("the look changed files in the exploration itself, outside its scratch folder ("
                            + ", ".join(ran["meddled"][:5]) + "): a look writes only into its own folder. A file it added was "
                            "taken out again; a file it changed or removed could not be put back")
        for rel, q in sorted(ran["new"].items()):
            if kept_place(rel):
                not_kept.append({"file": rel, "why": "a look leaves nothing in a place the tool or another role keeps"})
                continue
            if MARIMO_CACHE in Path(rel).parts:
                not_kept.append({"file": rel, "why": "marimo's cache of a notebook's outputs: the outputs are in the receipt and the page"})
                continue
            crossed = file_problems(q, sa, rel, figure=rel.startswith("figures/"), written=True)
            if crossed:
                crossing += crossed
                not_kept.append({"file": rel, "why": "it crosses the fence"})
                continue
            if rel.lower().endswith(".ipynb"):  # a Jupyter notebook is kept only stripped of its outputs, where data could hide
                try:
                    nb_ = read_ipynb(q, rel)
                except Refused:
                    not_kept.append({"file": rel, "why": "named like a Jupyter notebook and not one the tool can read and strip"})
                    continue
                if any(ipynb_left(nb_).values()):
                    q.write_text(json.dumps(stripped_ipynb(nb_), indent=1, ensure_ascii=False) + "\n")
                    not_kept.append({"file": rel, "why": "kept stripped: its outputs and execution counts were taken out", "stripped": ipynb_left(nb_)})
            wrote[rel] = sf.sha_file(q)
            (x.d / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(q, x.d / rel)
        not_kept += [{"file": rel, "why": "a link, or not a plain file"} for rel in ran["odd"]]
        not_kept += [{"file": rel, "why": "a file the look was given, changed in the scratch folder; the original is untouched"} for rel in ran["changed"]]
    finally:
        shutil.rmtree(ran["scratch"], ignore_errors=True)
    if withheld:
        out = err = "[withheld by the tool: what the look printed crosses the fence, so it is neither kept nor shown]\n"
    (x.d / out_rel).write_text(f"[{WAY}: output of {lid}]\n" + out)
    if err.strip():
        (x.d / err_rel).write_text(f"[{WAY}: standard error of {lid}; not part of the output a recheck compares]\n" + err)
    figures = [{"file": rel, "sha256": sha_, "bytes": (x.d / rel).stat().st_size} for rel, sha_ in sorted(wrote.items())
               if rel.startswith("figures/") and Path(rel).suffix.lower() in FIGURES]
    if page and page in wrote:  # the notebook's page: a figure a person opens in a browser
        figures.append({"file": page, "sha256": wrote[page], "bytes": (x.d / page).stat().st_size, "page": SECOND_RUN, "quotable": False})
    crossing += [f"set-aside data appeared at {p}" for p in set_aside_present(sa)]
    inputs = [{"word": f["word"], "sha256": f["sha256"], "bytes": f["bytes"]} for f in placed if f["role"] != "script"]
    parquet_read = {f["word"]: parquet_in_words(Path(os.path.normpath(x.d / f["from"]))) for f in placed
                    if f["role"] != "script" and stac_tool().is_parquet(Path(os.path.normpath(x.d / f["from"])))}
    declared = sum(int(n) for n in COMPARISONS.findall(out))
    how = {"folder": "a scratch folder that held the files below and nothing else", "confined": ran["confined"], "placed": placed,
           "argv_as_run": argv_as_run, "not_kept": not_kept, "processes_ended": ran["ended"],
           "fence": ran["fence"], "interpreter": ran["interpreter"], "environment": ran["environment"],
           "launcher_settings": ran["settings"], "interpreter_file": ran.get("interpreter_file")}
    if parquet_read:
        how["parquet_read_by_the_fence"] = parquet_read
    if notebook:
        how["notebook"] = {"kind": "marimo", "run_as": "a script, top to bottom in the order its cells depend on each other (python NOTEBOOK)",
                           "numbers": "only what the notebook printed is the look's output; what a cell shows without printing is not"}
        if page:
            how["notebook"]["page"] = ({"file": page, "sha256": wrote[page], "exported": SECOND_RUN, "quotable": False} if page in wrote
                                       else {"file": None, "not_exported": (f"the export ended {exported['code']}: " + (exported.get("why_not") or (exported["err"] or "").strip()[-300:]))
                                             if exported else "the look did not end well, so its page was not exported"})
    if converted:
        how["notebook"]["converted_from_jupyter"] = converted
        how["given_as"] = given_as
    receipt = {"id": lid, "why": a.why, "argv": argv, "launcher": launcher, "script": {"word": script, "sha256": placed[0]["sha256"]},
               "inputs": inputs, "exit_code": code, "output": {"file": out_rel, "sha256": sf.sha_file(x.d / out_rel)},
               "standard_error": {"file": err_rel, "sha256": sf.sha_file(x.d / err_rel)} if err.strip() else None,
               "figures": figures, "comparisons_declared": declared, "wrote": wrote, "ran_in": how, "at": sf.now(), "by": a.by}
    sha = write_json(x.d / f"receipts/{lid}.json", receipt)
    x.add(a.by, "look.run", {"id": lid, "why": a.why, "argv": argv, "script_sha": receipt["script"]["sha256"], "inputs": inputs,
                             "exit_code": code, "output_sha": receipt["output"]["sha256"], "receipt_sha": sha,
                             "streams": "separate", "err_sha": receipt["standard_error"]["sha256"] if err.strip() else None,
                             "figures": figures, "comparisons_declared": declared,
                             "wrote": wrote, "ran_in": how, "out_head": out[:1500]})
    if crossing:
        x.add(a.by, "fence.breached", {"look": lid, "what": crossing})
    print(out, end="" if out.endswith("\n") or not out else "\n")
    if err.strip():
        print(err, end="" if err.endswith("\n") else "\n", file=sys.stderr)
    print(f"[{lid} logged ({WAY}), exit {code}, {len(inputs)} file(s) named, output in {out_rel}"
          + (f", {len(figures)} figure(s): {', '.join(f_['file'] for f_ in figures)}" if figures else "")
          + ("; the script could open only the system's folders, its interpreter and its own scratch folder" if ran["confined"] == CONFINED_BY_THE_KERNEL
             else "; NOT confined by the kernel on this machine: the script ran in a scratch folder, and a path it built itself was not stopped ("
                  + str(ran["fence"].get("why_not")) + ")")
          + (f"; {len(not_kept)} file(s) it wrote were not kept" if not_kept else "")
          + (f"; {ran['ended']} process(es) it left running were ended" if ran["ended"] else "") + "]")
    if crossing:
        raise Refused(f"{lid} crossed the fence ({crossing[0]}). The exploration is spoiled: no lead and "
                      "no hand-over can come from it, and the data it held out is no longer held out for this subject")


def free_port() -> int:
    with socket.socket() as so:
        so.bind(("127.0.0.1", 0))
        return so.getsockname()[1]


def listening(port: int) -> bool:
    with contextlib.suppress(OSError):
        socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
        return True
    return False


def processes_under(pid: int) -> list:
    """The processes whose parent is `pid`, read from /proc; empty where there is none."""
    out = []
    with contextlib.suppress(OSError, ValueError):
        for task in os.listdir(f"/proc/{pid}/task"):
            out += [int(q) for q in Path(f"/proc/{pid}/task/{task}/children").read_text().split()]
    return out


def cmd_session(x: Exploration, a) -> None:
    """A notebook session: marimo's editor inside the fence, in a scratch folder holding the notebook and the working data the
    session declares, bound to this machine's loopback address. The log holds its start (with the notebook's checksum), each
    saved version of the notebook (kept under sessions/) and its end. A cell run is not logged, and no number seen in a session
    is quotable until the final notebook has run as a look."""
    ev = x.events()
    sa = x.started()["data"]["set_aside"]
    if breached(ev):
        raise Refused("this exploration is spoiled: set-aside data reached it (see fence.breached in the log). Nothing more is looked at here")
    if not last(ev, "knowledge.listed"):
        raise Refused("nothing has been looked up yet: run `known` first, so the exploring starts from what is already known")
    if not last(ev, "knowledge.read") and any(e["data"]["concepts"] for e in ev if e["kind"] == "knowledge.listed"):
        raise Refused("pages were listed and none is recorded as read: read what is known and record it with `read`, then open a session")
    word = str(a.notebook)
    f = Path(os.path.normpath(x.d / word))
    if Path(word).is_absolute() or ".." in Path(word).parts or not f.is_relative_to(x.d) or f.suffix != ".py" or kept_place(Path(word).as_posix()):
        raise Refused("`--notebook` is a marimo notebook in the exploration, such as looks/NAME.py; a new one is made there if it is missing")
    if set_aside_present(sa):
        raise Refused(f"set-aside data is in the workspace ({set_aside_present(sa)[0]}); no session is opened beside it")
    new = not f.exists() and not f.is_symlink()
    if not new and (f.is_symlink() or not f.is_file()):
        raise Refused(f"`{word}` is not a plain file")
    text = NEW_NOTEBOOK if new else f.read_text(errors="replace")
    if not (marimo_notebook(text) and declares_marimo(text)):
        raise Refused(f"`{word}` is not a marimo notebook whose inline dependencies name marimo (such as \"{MARIMO}\"); convert a Jupyter "
                      "notebook first by giving it as a look, or name a new file and the tool makes an empty notebook there")
    problems, files = text_problems(text, sa, f"the notebook `{word}`"), {}
    for w in a.data or []:
        why_not, named = word_problems(x, str(w))
        problems += why_not
        files.update({c: g for c, g in named})
        if not named and not why_not:
            problems.append(f"`--data {w}` names no existing file")
    for tok, g in files.items():
        problems += file_problems(g, sa, tok) + [q for q in [place_problem(x, tok, g)] if q]
    problems += cut_off_problems(x, sa, files)
    if problems:
        x.add(a.by, "look.refused", {"argv": ["session", word, *map(str, a.data or [])], "why": "a notebook session", "session": True,
                                     "refused_because": problems})
        raise Refused("this session names what was set aside, or names it in a way the tool cannot confine, so it is not opened "
                      "(the refusal is logged): " + "; ".join(problems[:4]))
    if new:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    sid = f"SESSION-{count(ev, 'session.started') + 1:03d}"
    scratch = fence.make_scratch("sf-session-")
    work = scratch / "work"
    taken, placed = {}, []
    try:
        nb_at = place(x, f, taken)
        (work / nb_at).parent.mkdir(parents=True, exist_ok=True)
        (work / nb_at).write_bytes(f.read_bytes())
        for n, (tok, g) in enumerate(files.items(), 1):  # in the order given: the notebook gets them as its arguments, in that order
            at = place(x, g, taken, f"{n:02d}-")
            (work / at).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(g, work / at)
            if sf.sha_file(work / at) != sf.sha_file(g):
                raise Refused(f"`{tok}` changed while it was copied into the session's folder; nothing is opened")
            placed.append({"word": tok, "at": at, "sha256": sf.sha_file(g), "bytes": g.stat().st_size})
        try:
            ready = fence.prepare_interpreter(["uv", "run"], work / nb_at, scratch / "private", pin=sf.scripts_pin(), untrusted=[x.d])
        except fence.Cannot as why:
            raise Refused(f"the session was not opened: {why}")
        token, port = secrets.token_urlsafe(24), int(a.port) if a.port else free_port()
        (scratch / "private" / "token").write_text(token)
        argv = [ready["python"], "-m", "marimo", "-q", "edit", nb_at, "--headless", "--host", "127.0.0.1", "--port", str(port),
                "--token-password-file", str(scratch / "private" / "token"), "--skip-update-check", "--no-sandbox", "--timeout", str(a.idle_minutes),
                *(["--", *(p_["at"] for p_ in placed)] if placed else [])]
        env = fence.minimal_environment(scratch, ready["python"], mark=("SF_INSIDE_A_LOOK", x.d.name))
        never_read = [str(x.d), str(x.log), str(HERE / "explore.py")] + [str(q) for q in sa.get("paths") or []]
        kernel = bool(landlock())
        before = x.listing()
        with x.held() as held:  # no other command writes to this exploration while the session is open

            def put(kind: str, data: dict) -> dict:
                if any(e["kind"] == "exploration.ended" for e in x.read_held(held)):
                    raise Refused("this exploration has ended")
                return x._append(held, a.by, kind, {"way": WAY, **data})
            first = sf.sha_file(f)
            put("session.started", {"session": sid, "notebook": word, "notebook_sha256": first, "new_notebook": new, "data": placed,
                                    "folder": str(scratch), "address": f"127.0.0.1:{port}", "marimo": marimo_installed(ready["python"]),
                                    "interpreter": ready["how"], "interpreter_file": ready.get("interpreter"),
                                    "packages_from": ready.get("settings"), "fence": "kernel" if kernel else SCRATCH_ONLY})
            box, keeper, stop = {}, {}, {}

            def serve() -> None:
                try:
                    box["ran"] = fence.run_fenced(argv, work, env, scratch, [*ready["read"], str(scratch / "private")],
                                                  [str(scratch / sub) for sub in ("work", "tmp", "cache", "home")], never_read=never_read,
                                                  never_write=[str(x.d)], kernel=kernel, on_start=lambda pid: keeper.setdefault("pid", pid))
                except fence.Cannot as why:
                    box["cannot"] = str(why)
            server = threading.Thread(target=serve, daemon=True)
            versions, state = [], {"sha": first, "pending": None}

            def poll() -> None:
                q = work / nb_at
                try:
                    raw = q.read_bytes() if q.is_file() and not q.is_symlink() else None
                except OSError:
                    raw = None
                if raw is None:
                    return
                h = hashlib.sha256(raw).hexdigest()
                if h == state["sha"]:
                    state["pending"] = None
                    return
                if state["pending"] != h:  # seen once: wait one more look for the file to settle
                    state["pending"] = h
                    return
                n = len(versions) + 1
                rel = f"sessions/{sid}/v{n:03d}.py"
                (x.d / rel).parent.mkdir(parents=True, exist_ok=True)
                (x.d / rel).write_bytes(raw)
                names = text_problems(raw.decode("utf-8", "replace"), sa, f"version {n} of the notebook")
                put("session.saved", {"session": sid, "version": n, "file": rel, "sha256": h, "names_set_aside": names[:3]})
                versions.append({"version": n, "file": rel, "sha256": h})
                state.update(sha=h, pending=None)
                print(f"[{sid}: version {n} of {word} saved, kept as {rel}]", flush=True)

            def asked(signum, _frame) -> None:
                stop.setdefault("why", f"ended by {signal.Signals(signum).name}")
            old = {sig: signal.signal(sig, asked) for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
            how = None
            try:
                server.start()
                shown = False
                while server.is_alive():
                    if not shown and listening(port):
                        shown = True
                        print(f"[{sid} is open in {word} at http://127.0.0.1:{port}/?access_token={token} on this machine only.\n"
                              f" The notebook sees {len(placed)} file(s) of working data beside it: "
                              + (", ".join(f"{p_['at']}" for p_ in placed) or "none") + f". Its folder is {work}.\n"
                              " Each save is kept as a version (marimo also saves as you type); a cell run is not logged.\n"
                              " End it with Ctrl-C here. Then run the notebook once as a look before quoting any number it showed.]", flush=True)
                    poll()
                    if stop.get("why"):
                        how = stop["why"]
                        for pid in processes_under(keeper.get("pid") or 0):  # the server, which ends its kernels as it stops
                            with contextlib.suppress(ProcessLookupError, PermissionError):
                                os.killpg(pid, signal.SIGTERM)
                        server.join(20)
                        if server.is_alive() and keeper.get("pid"):
                            for pid in processes_under(keeper["pid"]):
                                with contextlib.suppress(ProcessLookupError, PermissionError):
                                    os.killpg(pid, signal.SIGKILL)
                        break
                    time.sleep(0.25)
                server.join(60)
            finally:
                for sig, handler in old.items():
                    signal.signal(sig, handler)
            poll()
            poll()  # a save made as it ended
            ran = box.get("ran")
            if ran is None or ran.get("not_run"):
                why = box.get("cannot") or (ran or {}).get("fence", {}).get("why_not") or "the server did not start"
                put("session.ended", {"session": sid, "versions": len(versions), "not_run": True, "why_not": why})
                raise Refused(f"the session was not opened: this machine has a kernel fence and it could not be put up or did not hold, "
                              f"or the server could not start ({why}). A session does not fall back to running without it")
            final = state["sha"]
            written = final != first
            if written:
                f.write_bytes((x.d / versions[-1]["file"]).read_bytes())
            after = x.listing()
            ours = {word, *(v["file"] for v in versions)}
            meddled = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k) and k not in ours)
            crossing = text_problems(ran["out"], sa, "what the session's server printed") + text_problems(ran["err"], sa, "what the session's server wrote to standard error")
            if ran["left_alive"]:
                crossing.append(f"the session left {ran['left_alive']} process(es) running that could not be ended")
            if ran["fence"].get("tools_changed"):
                crossing.append("the session ran without a kernel fence, and what the tools run from changed while it ran ("
                                + ", ".join(ran["fence"]["tools_changed"][:5]) + ")")
            if meddled:
                crossing.append("the session changed files in the exploration itself, outside its scratch folder (" + ", ".join(meddled[:5]) + ")")
            ended = put("session.ended", {
                "session": sid, "versions": len(versions), "final_sha256": final, "notebook": word, "written_back": written,
                "how_it_ended": how or "the server stopped by itself (marimo's own shutdown, or no browser for the idle minutes)",
                "exit_code": ran["code"], "processes_ended": ran["ended"], "left_alive": ran["left_alive"], "confined": ran["confined"],
                "fence": ran["fence"], "cell_runs": "not logged: a session logs each saved version of its notebook, never a cell run",
                "quotable": "nothing yet: a number this session showed is quotable once the final notebook has run as a look"})
            if crossing:
                put("fence.breached", {"look": sid, "session": sid, "what": crossing})
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print(f"[{sid} ended ({WAY}): {len(versions)} saved version(s), the last kept in {word} (sha256 {final[:12]}); the log holds "
          f"the start, each version and the end, event {ended['seq']}. " + ("Confined by the kernel" if ran["confined"] == CONFINED_BY_THE_KERNEL
          else "NOT confined by the kernel on this machine: the notebook ran in a scratch folder only") + ". Nothing it showed is quotable "
          f"yet: run it once as a look, `explore.py look ... -- uv run {word}`]")
    if crossing:
        raise Refused(f"{sid} crossed the fence ({crossing[0]}). The exploration is spoiled: no lead and no hand-over can come from it")


def without_warnings(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not ln.startswith("warning: "))


def run_variant(x: Exploration, sa: dict, d: dict, receipt: dict, variant: str) -> None:
    """A reviewer's variant of a logged look: its own script in the look's place, in the same scratch folder with the same
    files by checksum and the same fence, logged nowhere. The reviewer lists each one in the review with what it showed."""
    how_run = d.get("ran_in")
    if not how_run:
        raise Refused(f"{d['id']} was logged before looks ran in a scratch folder: a variant runs only in a look's scratch folder")
    f = Path(os.path.normpath(x.d / variant))
    if not (f.is_file() and not f.is_symlink() and f.suffix == ".py" and f.parent == x.d / "review"):
        raise Refused("`--variant` is a Python script the reviewer wrote in the exploration's review/ folder")
    problems = text_problems(f.read_text(errors="replace"), sa, f"the variant `{variant}`")
    problems += cut_off_problems(x, sa, {variant: f})
    for g in how_run["placed"]:
        if g["role"] != "script" and sf.sha_file(Path(os.path.normpath(x.d / g["from"]))) != g["sha256"]:
            problems.append(f"`{g['from']}` is not the file {d['id']} was given")
    if problems:
        raise Refused("the variant is not run: " + "; ".join(problems[:4]))
    placed = [dict(g, **{"from": os.path.relpath(f, x.d), "sha256": sf.sha_file(f)}) if g["role"] == "script" else g for g in how_run["placed"]]
    at_script = d["argv"].index(receipt["script"]["word"], 1)
    ran = run_in_scratch(x, sa, how_run["argv_as_run"], d["argv"][:at_script], placed)
    shutil.rmtree(ran["scratch"], ignore_errors=True)
    if ran["log_changed"] or ran["meddled"]:
        raise Refused("the variant changed the exploration while it ran: a script writes only into its own scratch folder")
    crossing = text_problems(ran["out"], sa, "what the variant printed") + text_problems(ran["err"], sa, "what the variant wrote to standard error")
    if crossing:
        raise Refused("what the variant printed crosses the fence, so it is not shown: " + crossing[0])
    print(ran["out"], end="" if ran["out"].endswith("\n") else "\n")
    print(f"[a variant of {d['id']} ({WAY}), run by the reviewer in the look's scratch folder with the same {len(placed) - 1} file(s) by "
          f"checksum: exit {ran['code']}. It is not logged and changes nothing in the exploration: list it in your review, with what it showed]")


def cmd_recheck(x: Exploration, a) -> None:
    """Run a logged look again and compare what comes out, without adding a look: for the review agent. With
    `--variant`, run the reviewer's own script in the look's place instead, unlogged."""
    ev = x.events()
    sa = x.started()["data"]["set_aside"]
    e = next((e for e in ev if e["kind"] == "look.run" and e["data"]["id"] == a.look), None)
    if e is None:
        raise Refused(f"there is no {a.look} in the log")
    d = e["data"]
    receipt = json.loads((x.d / f"receipts/{d['id']}.json").read_text())
    if getattr(a, "variant", None):
        if set_aside_present(sa):
            raise Refused("set-aside data is in the workspace; nothing is run")
        return run_variant(x, sa, d, receipt, a.variant)
    script = x.d / receipt["script"]["word"]
    if sf.sha_file(script) != d["script_sha"]:
        raise Refused(f"the script of {d['id']} is not the script that was logged; nothing is run")
    for i in d["inputs"]:
        if sf.sha_file(x.d / i["word"]) != i["sha256"]:
            raise Refused(f"`{i['word']}` is not the file {d['id']} read; nothing is run")
    if set_aside_present(sa):
        raise Refused("set-aside data is in the workspace; nothing is run")
    late = cut_off_problems(x, sa, {f["from"]: Path(os.path.normpath(x.d / f["from"])) for f in (d.get("ran_in") or {}).get("placed") or []}
                            or {i["word"]: x.d / i["word"] for i in d["inputs"]})
    if late:
        raise Refused("nothing is run: " + "; ".join(late[:3]))
    head = f"[{WAY}: output of {d['id']}]\n"
    how_run = d.get("ran_in")
    if how_run:  # the look ran in a scratch folder: the same folder is built again from the same files, by checksum
        for f in how_run["placed"]:
            if sf.sha_file(Path(os.path.normpath(x.d / f["from"]))) != f["sha256"]:
                raise Refused(f"`{f['from']}` is not the file {d['id']} was given; nothing is run")
        at_script = d["argv"].index(receipt["script"]["word"], 1)
        ran = run_in_scratch(x, sa, how_run["argv_as_run"], d["argv"][:at_script], how_run["placed"])
        shutil.rmtree(ran["scratch"], ignore_errors=True)
        if ran["log_changed"] or ran["meddled"]:
            raise Refused(f"the script of {d['id']} changed the exploration while it was run again ("
                          + ", ".join((["the log, which the tool put back"] if ran["log_changed"] else []) + ran["meddled"][:5])
                          + "): a look writes only into its own scratch folder")
        code, out = ran["code"], ran["out"]
        pinned = (f"it ran in a scratch folder holding the {len(how_run['placed'])} file(s) the look was given, each the same by checksum, "
                  + ("and the kernel kept it from opening anything else but the system's folders"
                     if ran["confined"] == CONFINED_BY_THE_KERNEL else
                     "but this machine has no kernel fence, so a file the script opens by a path it builds itself is not pinned"))
        same = sf.sha_text(head + out) == d["output_sha"] and code == d["exit_code"]
        how = "the output is identical to what was logged"
    else:  # a look logged before looks ran in a scratch folder: run the old way, in a copy of the exploration
        old = fence.make_scratch("sf-recheck-")
        copy = x.d.parent / f".recheck-{os.getpid()}"  # a copy at the same depth, so the look's relative paths still resolve
        separate = d.get("streams") == "separate"  # a look logged before the tool kept standard error apart has both in its output
        try:  # the copy holds no log; the script runs in the kernel fence where the machine has one, as every look does (A5-11)
            shutil.copytree(x.d, copy, symlinks=True, ignore=lambda folder, names: [n for n in names if Path(folder) == x.d and n == x.log.name])
            at_script = d["argv"].index(receipt["script"]["word"], 1)
            ready = fence.prepare_interpreter(d["argv"][:at_script], copy / receipt["script"]["word"], old / "private",
                                              pin=sf.scripts_pin(), untrusted=[x.d, copy])
            named = [os.path.normpath(copy / i["word"]) for i in d["inputs"]]
            readable = [*ready["read"], str(old / "private"), str(copy), *(q for q in named if os.path.isfile(q))]
            again = fence.run_fenced([ready["python"], *d["argv"][at_script:]], copy, fence.minimal_environment(old, ready["python"], mark=("SF_INSIDE_A_LOOK", x.d.name)),
                                     old, readable, [str(copy), *(str(old / sub) for sub in ("tmp", "cache", "home"))],
                                     never_read=[str(x.d), str(x.log), str(HERE / "explore.py")] + [str(q) for q in sa.get("paths") or []],
                                     never_write=[str(x.d)], kernel=bool(landlock()), merged=not separate)
            if again["not_run"]:
                raise Refused("the look was not run again: this machine has a kernel fence, and it could not be put up or did not hold ("
                              + str(again["fence"].get("why_not")) + "). A recheck does not fall back to running without it")
            code, out = again["code"], again["out"]
            confined_again = again["confined"]
        except fence.Cannot as why:
            raise Refused(f"the look was not run again: {why}")
        finally:
            shutil.rmtree(old, ignore_errors=True)
            shutil.rmtree(copy, ignore_errors=True)
        pinned = ("this look was logged before looks ran in a scratch folder: only its script and the files its command names are "
                  "the same by checksum, " + ("and the kernel kept it to a copy of the exploration without its log, those files and the "
                                             "system's folders" if confined_again == CONFINED_BY_THE_KERNEL else
                                             "and this machine has no kernel fence, so a file the script opens without the command naming it is not pinned"))
        same = sf.sha_text(head + out) == d["output_sha"] and code == d["exit_code"]
        how = "the output is identical to what was logged"
        if not same and not separate and code == d["exit_code"]:
            # an old receipt holds the launcher's warnings in its output; they come and go with the machine, the numbers do not
            logged = (x.d / f"receipts/{d['id']}.out.txt").read_text(errors="replace")
            if sf.sha_text(logged) == d["output_sha"] and without_warnings(logged) == without_warnings(head + out):
                same, how = True, ("the output is identical to what was logged once the launcher's `warning:` lines are set aside "
                                   "(this look was logged before the tool kept standard error apart)")
    print(out, end="" if out.endswith("\n") else "\n")
    print(f"[recheck of {d['id']} ({WAY}): exit {code}; " + (how if same else "THE OUTPUT DIFFERS from what was logged") + f"; {pinned}]")
    if not same:
        raise Refused(f"{d['id']} does not reproduce: run again, the same script on the same files gives another output")


def cmd_choice(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    alts = [s.strip() for s in a.alternative or [] if s.strip()]
    if not alts:
        raise Refused("a choice has at least one alternative (`--alternative`, repeatable): what else could have been done")
    if a.look and not any(e["kind"] == "look.run" and e["data"]["id"] == a.look for e in ev):
        raise Refused(f"there is no {a.look} in the log")
    cid = f"CHOICE-{count(ev, 'choice.recorded') + 1:03d}"
    looks = [e["data"]["id"] for e in ev if e["kind"] == "look.run"]
    x.add(a.by, "choice.recorded", {"id": cid, "choice": a.choice, "alternatives": alts, "rests_on": a.rests_on, "look": a.look,
                                    "after_looks": len(looks), "after": looks[-1] if looks else None})
    print(f"{cid} recorded ({WAY}): {a.choice}\n"
          + (f"[written down after {looks[-1]}: {len(looks)} look(s) had run, and the lead will say so]" if looks
             else "[written down before any look, and the lead will say so]"))


def cmd_note(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    if a.kind not in NOTE_KINDS:
        raise Refused(f"kind is one of {NOTE_KINDS}")
    nid = f"NOTE-{count(ev, 'note.raised') + 1:03d}"
    evidence = None
    if a.evidence:
        f = (x.d / a.evidence).resolve()
        if not f.is_file():
            raise Refused(f"the evidence file {a.evidence} does not exist (paths are read from the exploration directory)")
        evidence = {"path": os.path.relpath(f, x.d), "sha256": sf.sha_file(f)}
    fp = x.d / "notes" / f"{nid}.json"
    if fp.exists():
        raise Refused(f"{fp.name} already exists and is not in the log")
    note = {"id": nid, "at": sf.now(), "by": a.by, "kind": a.kind, "about": a.about, "text": a.text, "evidence": evidence,
            "status": "open", "from": "an exploration: what it says was seen while exploring and is not a tested claim"}
    sha = write_json(fp, note)
    x.add(a.by, "note.raised", {"id": nid, "kind": a.kind, "about": a.about, "text": a.text, "evidence": evidence, "sha": sha})
    print(f"note {nid} recorded ({WAY}; {a.kind}: {a.about})")


_part("lead")  # tools/parts/explore/lead.py: the lead: its numbers checked against the looks, its words, and a correction


def cmd_review(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    if a.verdict not in VERDICTS:
        raise Refused(f"the verdict is one of {VERDICTS}")
    if not last(ev, "lead.recorded") and not last(ev, "exploration.ended"):
        raise Refused("there is nothing to review yet: no lead is recorded and the exploration has not ended")
    if a.by.casefold() in did_the_work(ev):
        raise Refused(f"{a.by} did part of this exploration; the review is by an agent that did none of it")
    target = last(ev, "lead.recorded") or last(ev, "exploration.ended")
    named = reviewers(ev, target["seq"])
    if a.by.casefold() not in named:
        raise Refused(f"{a.by} was not named as a reviewer of this exploration before "
                      + (f"lead version {target['data']['version']} was recorded" if target["kind"] == "lead.recorded" else "it ended")
                      + ". A review comes from a reviewer the coordinating step named in the log beforehand (`explore.py reviewer`), "
                      "never from a name first typed at the review"
                      + (f". Named in time: {', '.join(sorted(named))}" if named else ""))
    if named[a.by.casefold()].casefold() in did_the_work(ev):
        raise Refused(f"{a.by} was named as a reviewer by {named[a.by.casefold()]}, who did part of this exploration; a reviewer "
                      "is named by someone who did none of it")
    src = Path(a.file).resolve()
    if not src.is_file():
        raise Refused(f"the review file {a.file} does not exist")
    on_file = lead_on_file(ev)
    if on_file:  # the verdict is for the words the reviewer read, not for whatever stands when the command arrives
        read = str(getattr(a, "read_lead", None) or "").strip().lower()
        if not read:
            raise Refused("`--read-lead` gives the sha256 of the lead.json you read (`status` prints it as `lead_json_sha256`): a "
                          "review is recorded for the words the reviewer read")
        if read != on_file["data"]["json_sha"]:
            raise Refused(f"the lead on file (lead.json, sha256 {on_file['data']['json_sha']}) is not the one you read (sha256 {read}): it "
                          "was revised or its wording corrected since. Read the lead as it stands and review that")
    n = count(ev, "review.verdict") + 1
    dest = x.d / "verdicts" / f"REVIEW-{n:03d}.md"
    if src != dest:
        shutil.copyfile(src, dest)
    lead = last(ev, "lead.recorded")
    x.add(a.by, "review.verdict", {"n": n, "verdict": a.verdict, "file": f"verdicts/{dest.name}", "sha": sf.sha_file(dest),
                                   "of_lead_version": lead["data"]["version"] if lead else None,
                                   "of_lead_json_sha": lead_on_file(ev)["data"]["json_sha"] if lead else None,
                                   "corrections_seen": sum(1 for e in ev if lead and e["kind"] == "lead.corrected" and e["seq"] > lead["seq"])})
    print(f"review {n} recorded ({WAY}): {a.verdict}")
    for line in sf.flags_in_words([f for f in lead_overclaiming(x, x.events()) if f["what"] == f"verdicts/{dest.name}"]):
        print(f"overclaiming check (a warning, not a refusal): {line}")


def cmd_reviewer(x: Exploration, a) -> None:
    """Name who will review this exploration. It is done by whoever coordinates the work, before a lead exists."""
    ev = x.events()
    x.started()
    x.check_actor(a.by)
    x.check_actor(a.reviewer)
    worked = did_the_work(ev)
    if a.by.casefold() in worked:
        raise Refused(f"{a.by} did part of this exploration; the reviewer is named by the coordinating step, which did none of it")
    if a.reviewer.casefold() in worked:
        raise Refused(f"{a.reviewer} did part of this exploration; a reviewer did none of it")
    if a.reviewer.casefold() == a.by.casefold():
        raise Refused("whoever names the reviewer is not the reviewer")
    if a.reviewer.casefold() in reviewers(ev, len(ev)):
        raise Refused(f"{a.reviewer} is already named as a reviewer of this exploration")
    x.add(a.by, "reviewer.named", {"reviewer": a.reviewer})
    lead = last(ev, "lead.recorded")
    print(f"reviewer named ({WAY}): {a.reviewer}"
          + (f". Lead version {lead['data']['version']} was recorded before this, so {a.reviewer} can review the next version, not that one"
             if lead else ". A review of any lead recorded from now on is taken from this name"))


_part("so_what")  # tools/parts/explore/so_what.py: the person's so what on a reviewed lead: the question, the answer, its standing


def cmd_end(x: Exploration, a) -> None:
    ev = x.events()
    x.started()
    if a.outcome not in OUTCOMES:
        raise Refused(f"an exploration ends as one of {OUTCOMES}")
    if a.outcome == "lead-noted":
        raise Refused("an exploration ends as a lead noted when a person says the reviewed lead is not interesting (`so-what --answer "
                      "not-interesting`), and that ends it; no agent ends one so")
    data = {"outcome": a.outcome, "summary": a.summary}
    if a.outcome == "lead":
        if breached(ev):
            raise Refused("this exploration is spoiled; it can end as a stop, not as a lead")
        if not last(ev, "lead.recorded"):
            raise Refused("no lead is recorded; record it with `lead`, or end as a note, a method or a stop")
        if not reviewed(ev):
            raise Refused("the latest lead has not been reviewed: an exploration ends as a lead only after a review agent "
                          "has looked at the lead it ends on. Hand it back for review; `end` comes after the review is answered")
        if not review_stands(ev):
            raise Refused("the lead was corrected after it was reviewed: the review covers the words the reviewer saw, not the "
                          "words that stand now. Hand it back for review; `end` comes after the corrected lead has been reviewed")
        wanting = so_what_problems(ev)
        if wanting:
            raise Refused("an exploration ends as a lead once a person has said the reviewed lead is worth confirming: "
                          + wanting[0] + ". Results that are technically right are often unremarkable until somebody who knows the "
                          "field says why they matter; the coordinating agent asks the person (the question can be drafted with `ask-so-what`)")
    if a.outcome == "note" and not count(ev, "note.raised"):
        raise Refused("no note is recorded; record it with `note`")
    if a.outcome == "method":
        f = (x.d / (a.file or "")).resolve()
        if not a.file or not f.is_file() or not f.is_relative_to(x.d):
            raise Refused("ending as a method names the method's script inside the exploration (`--file`)")
        data["method"] = {"file": os.path.relpath(f, x.d), "sha256": sf.sha_file(f)}
    if not str(a.summary or "").strip():
        raise Refused("`--summary` says in a sentence what the exploration came to")
    x.add(a.by, "exploration.ended", data)
    print(f"ended ({WAY}) as a {a.outcome}." + (" Next: `hand-over`, by the coordinating agent." if a.outcome == "lead" else ""))


def handover_problems(x: Exploration, ev: list) -> list:
    start, p = ev[0], []
    sa = start["data"]["set_aside"]
    ended, lead = last(ev, "exploration.ended"), last(ev, "lead.recorded")
    if sa["how"] == "nothing":
        p.append("nothing was set aside, so there is no data a confirming study could hold out")
    if breached(ev):
        p.append("set-aside data reached this exploration, so it is no longer held out")
    if not ended or ended["data"]["outcome"] != "lead":
        p.append("the exploration has not ended as a lead")
    if lead:
        verdicts = [e for e in ev if e["kind"] == "review.verdict" and e["seq"] > lead["seq"]]
        if not verdicts:
            p.append("no review agent has looked at the latest lead")
        elif not review_stands(ev):
            p.append("the lead was corrected after its latest review, so no review covers the lead as it stands")
        for name, key in (("lead.json", "json_sha"), ("lead.md", "md_sha")):
            if sf.sha_file(x.d / name) != lead_on_file(ev)["data"][key]:
                p.append(f"{name} is not the lead that was recorded")
        p += so_what_problems(ev)
    mark = f"{start['seq']}:{start['hash']}"
    lines = [ln for ln in record_lines(x.record()) if ln.get("started") == mark]
    if not any(ln.get("kind") == "explored" for ln in lines) or (sa["how"] != "nothing" and not any(ln.get("kind") == "set-aside" for ln in lines)):
        p.append(f"the record ({start['data']['record']['path_from_exploration']}) no longer holds this exploration's lines")
    here = set_aside_present(sa)
    if here:
        p.append(f"set-aside data is in the workspace ({here[0]})")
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
        raise Refused("`--study-id` names the confirming study (for example STUDY-0002); it is not the exploration's name")
    said = so_what_now(ev)
    asked = so_what_ask_now(x, said, getattr(a, "factory", None))
    standing = so_what_standing(ev, said, asked)
    if standing == sf.PRACTICE and not practice_so_what(a):
        raise Refused("the person's so what on this lead was typed at a command line (practice), and on this factory a so what is a "
                      "person's comment on the tracking issue. A hand-over from a practice so what says so: add `--local-practice`, and the "
                      "lock request will show it")
    if standing == COMMENT_FOUND and not practice_so_what(a):
        raise Refused("the person's so what on this lead is a comment the platform did not confirm when asked now ("
                      + "; ".join((asked or {}).get("problems") or ["no answer"])[:300] + "): a comment recorded from a file is a file anybody "
                      "with the account can write. Hand over when the platform can be asked (a token and a network), or, to try the tools "
                      "out, with `--local-practice`, which the hand-over and the lock request show")
    lead = json.loads((x.d / "lead.json").read_text())
    sa, stub = start["data"]["set_aside"], lead["proposed_plan"]
    verdict = [e for e in ev if e["kind"] == "review.verdict"][-1]
    out = x.d / "hand-over"
    out.mkdir(exist_ok=True)
    w = sa.get("window")
    request = (x.d / "request.md").read_text().rstrip() + "\n\n---\n\n" + "\n".join([
        f"## From {start['data']['id']} (exploring, not a finding)", "",
        f"This request was first explored. The exploration ended in a lead, version {lead['version']}, which is {LEAD_STATUS}.", "",
        f"**The lead.** {lead['what_looks_true'].strip()}", "",
        f"**How it was found.** {lead['how_it_was_found'].strip()} {lead['tried']['looks']} looks were run, "
        f"{lead['tried']['failed']} failed, {lead['tried']['refused']} were refused at the fence."
        + (f" {lead['fenced']['in_a_scratch_folder_only']} of the looks ran in a scratch folder only, with no kernel fence."
           if (lead.get("fenced") or {}).get("in_a_scratch_folder_only") else "")
        + sessions_in_words(lead.get("sessions") or []), "",
        f"**The question proposed for the confirming study.** {stub['question']}", "",
        f"**The difference that matters, as proposed.** {stub['difference_that_matters']}", "",
        "**Already looked at (working data from now on).** " + str(sa["working"].get("description") or "see the exploration log") + "", "",
        *([f"**The fresh data, as proposed.** {sa['fresh_data']['kind_in_words'].capitalize()}, proposed by {sa['fresh_data']['proposed_by']} "
           f"at {sa['fresh_data']['proposed_at']} from metadata only; the proposal is `hand-over/fresh-data.yaml`, and the lock shows it in words.", ""]
          if sa.get("fresh_data") else []),
        "**Held out.** Only what the exploration set aside: " + (f"{w['start']} to {'onward' if w.get('open_ended') else w['end']}" if w
                                                               else ", ".join(sa.get("sites") or sa.get("releases") or []))
        + (f", after the cut-off {sa['cut_off']}; the study takes the cut-off and the working data's checksums from this exploration's "
           "start" if sa.get("cut_off") else "") + f". {sa.get('why')}", "",
        f"**The review of the lead.** {verdict['data']['verdict']} ({verdict['data']['file']} in the exploration), recorded "
        f"under the name {verdict['actor']}"
        + (f", who was named as a reviewer by {reviewers(ev, len(ev)).get(verdict['actor'].casefold())} before the lead was recorded"
           if verdict["actor"].casefold() in reviewers(ev, len(ev)) else "")
        + (f". The lead's wording was corrected {len(lead['corrections'])} time(s) before that review, and not since" if lead.get("corrections") else "")
        + f"; the exploring was done under {', '.join(sorted({e['actor'] for e in ev if e['kind'] in ('look.run', 'lead.recorded')}))}. "
        "Names are typed, not proven: whether the reviewer was a separate agent with a fresh context is in the run's record, not in this line.", "",
        f"**The so what.** {so_what_in_words(ev, said, asked)}" + (" (handed over in practice: the so what was not confirmed by the platform)"
                                                                  if standing != sf.VERIFIED else "") + ".", "",
        f"**The fit note.** {' '.join(sf.fit_in_words(last(ev, 'fit.noted'))[:2])}", "",
        f"Lead checksum (lead.json): {sf.sha_file(x.d / 'lead.json')}. Exploration log fingerprint: {ev[-1]['seq']}:{ev[-1]['hash']}.", ""])
    (out / "request.md").write_text(request)
    held = {"pair": sa["subject"], "why_this_window": sa.get("why")}
    fd = sa.get("fresh_data")
    if fd:  # the proposal and its seed travel with the hand-over, byte for byte, so the plan can name them and the lock show them
        src = Path(fd["file"])
        if sf.sha_file(src) != fd["sha256"]:
            raise Refused(f"the proposal of the fresh data this exploration set aside ({src}) is missing or changed since the start")
        shutil.copyfile(src, out / "fresh-data.yaml")
        if fresh_tool().seed_path(src).is_file():
            shutil.copyfile(fresh_tool().seed_path(src), out / "fresh-data.seed")
        held["fresh_data"] = os.path.relpath(out / "fresh-data.yaml", x.record().parent / a.study_id)
    if w:
        held["window"] = {"start": w["start"], "end": "CHOOSE: a date inside the set-aside window" if w.get("open_ended") else w["end"]}
    if sa.get("cut_off"):  # the release: its window starts the day after the cut-off
        held["window"] = {"start": (dt.date.fromisoformat(sa["cut_off"]) + dt.timedelta(days=1)).isoformat(),
                          "end": "CHOOSE: the last day of the last period the plan needs"}
    plan_stub = {"study": a.study_id, "question": stub["question"], "quantity_estimated": stub["quantity_estimated"],
                 "data": {"working": str(sa["working"].get("description") or "") + " Explored in " + start["data"]["id"]
                          + ": already seen, never held out.", "held_out": held},
                 "from_the_lead": {k: v for k, v in stub.items() if k not in ("question", "quantity_estimated")},
                 "choices_to_fix_in_the_plan": [f"{c['choice']}: {c['how']}" for c in lead["choices_that_would_change_it"]],
                 "pitfalls_to_make_hard_cases": lead["pitfalls"]}
    (out / "analysis-plan.stub.yaml").write_text(
        f"# Exploring: a stub from {start['data']['id']}, not an analysis plan. The study tool will not read this file.\n"
        "# The analysis agent writes analysis-plan.yaml from factory/templates/analysis-plan.yaml at the plan stage and takes\n"
        "# from here the question, the quantity, the data and the choices to fix. The held-out data may only be what the\n"
        "# exploration set aside; `explore.py check-study` refuses anything else.\n"
        + yaml.safe_dump(plan_stub, sort_keys=False, allow_unicode=True, width=110))
    study_dir = os.path.relpath(x.record().parent / a.study_id, x.d)
    command = ["uv", "run", "tools/sf.py", "start", "--study", f"<the exploration>/{study_dir}", "--id", a.study_id,
               "--question", stub["question"], "--request", "<the exploration>/hand-over/request.md", "--by", "agent:<the coordinating agent>", "--model", "<the model it runs as>"]
    figs = []
    (out / "figures").mkdir(exist_ok=True)
    for e in ev:  # every figure a look kept, by checksum, with the look's own reason as its caption: the lock shows them all
        if e["kind"] == "look.run":
            for fig in e["data"].get("figures") or []:
                src_fig = x.d / fig["file"]
                if sf.sha_file(src_fig) != fig["sha256"]:
                    raise Refused(f"the figure {fig['file']} of {e['data']['id']} is not the picture the look kept; nothing is handed over")
                name = f"{e['data']['id']}-{Path(fig['file']).name}"
                shutil.copyfile(src_fig, out / "figures" / name)
                figs.append({"file": f"figures/{name}", "sha256": fig["sha256"], "look": e["data"]["id"],
                             "caption": " ".join(str(e["data"].get("why") or "").split())[:300]})
    write_json(out / "figures.json", {"kind": "the exploration's figures, for the lock", "figures": figs})
    sha = write_json(out / "hand-over.json", {
        "kind": "hand-over", "from": start["data"]["id"], "for": "sf.py start", "study_id": a.study_id,
        "study_directory_from_exploration": study_dir, "question": stub["question"],
        "request": {"file": "hand-over/request.md", "sha256": sf.sha_file(out / "request.md")},
        "plan_stub": {"file": "hand-over/analysis-plan.stub.yaml", "sha256": sf.sha_file(out / "analysis-plan.stub.yaml")},
        "lead": {"version": lead["version"], "sha256": sf.sha_file(x.d / "lead.json"), "status": LEAD_STATUS},
        "review": verdict["data"], "so_what": {"seq": said["seq"], "hash": said["hash"], "answer": said["data"]["answer"], "by": said["actor"],
                                              "standing_at_the_hand_over": standing, "asked_at_the_hand_over": (asked or {}).get("asked_now_at"),
                                              "practice": standing != sf.VERIFIED,
                                              "note": "a standing shown here is what it was at the hand-over; the study asks the platform again"},
        "set_aside": sa, "record": start["data"]["record"], "start_command": command,
        "then": "after the plan is written: explore.py check-study --exploration <this> --study <the study>"})
    x.add(a.by, "handed.over", {"study_id": a.study_id, "hand_over_sha": sha,
                                "request_sha": sf.sha_file(out / "request.md"), "study_directory_from_exploration": study_dir})
    print(f"handed over ({WAY}): hand-over/request.md, hand-over/analysis-plan.stub.yaml, hand-over/hand-over.json.\n"
          f"Start the study with:\n  uv run tools/sf.py start --study {study_dir} --id {a.study_id} --question \"{stub['question']}\" "
          "--request hand-over/request.md --by agent:<the coordinating agent> --model <the model it runs as>\n(paths from the exploration directory)")


def study_problems(x: Exploration, study_dir: Path) -> list:
    ev = x.events()
    start = x.started()
    sa, p = start["data"]["set_aside"], []
    study = sf.Study(study_dir)
    sev = study.events()
    if not sev or sev[0]["kind"] != "study.started":
        return ["the study is not started"]
    over = last(ev, "handed.over")
    if not over:
        return ["this exploration was never handed over"]
    if (sf.request_of(sev) or {}).get("sha") != over["data"]["request_sha"]:
        p.append("the study was not started from this exploration's hand-over (its request is not hand-over/request.md)")
    if sa.get("cut_off"):  # the release the exploration set aside, as its start bound it, is the one the study started with
        rel = sf.release_of(sev) or {}
        bound = sorted(b["sha256"] for b in sa.get("bound") or [])
        if rel.get("cut_off") != sa["cut_off"] or sorted(w["sha256"] for w in rel.get("working") or []) != bound:
            p.append(f"the exploration set aside the release after {sa['cut_off']} and bound {len(bound)} working file(s) at its start, and "
                     "the study did not start with that cut-off and those files: start it from hand-over/request.md, which brings them")
    if sf.openings_path(study).resolve() != x.record().resolve():
        p.append(f"the study does not sit beside the record this exploration wrote to ({x.record()}), so the study tool "
                 "would not see what was explored")
    try:
        plan = study.plan()
    except Refused:
        return p + ["the study has no analysis plan yet: check it again when the plan is written"]
    held = (plan.get("data") or {}).get("held_out") or {}
    spec = (plan.get("tests") or {}).get("held-out") or {}
    pair = spec.get("pair") or held.get("pair")
    if not pair or sf.subject_key({}, {"pair": pair}) != subject_key(sa["subject"]):
        p.append("the plan's held-out subject (`pair`) is not the subject of this exploration, written the same way: the "
                 "record matches on it, so a different spelling would hide what was explored")
    window = sf.window_of(spec.get("window") or held.get("window"))
    working, aside = sa["working"].get("window"), sa.get("window")
    if aside:
        if window is None:
            p.append("the plan's held-out window is not two dates")
        elif not (aside["start"] <= window["start"] and window["end"] <= aside["end"]):
            p.append(f"the plan holds out {window['start']} to {window['end']}, which is not inside what the exploration set "
                     f"aside ({aside['start']} to {'onward' if aside.get('open_ended') else aside['end']})")
    if working and (window is None or sf.windows_overlap(window, core(working))):
        p.append("the plan's held-out window touches the window that was explored: data that was used to explore cannot "
                 "be used to confirm what the exploring found")
    if sa.get("fresh_data"):
        named = held.get("fresh_data")
        if not named or sf.sha_file(study.d / str(named)) != sa["fresh_data"]["sha256"]:
            p.append("the exploration set aside the fresh data a proposal named, and the plan's `data.held_out.fresh_data` does not name "
                     "that proposal, byte for byte (hand-over/fresh-data.yaml)")
    names = json.dumps(pair or {}).casefold() + " " + str(held.get("path") or "").casefold()
    if sa.get("sites") and not any(names_token(names, str(s), sa) for s in sa["sites"]):
        p.append(f"the plan's held-out subject names none of the sites that were set aside ({', '.join(sa['sites'])})")
    if sa.get("releases") and not any(str(s).casefold() in names for s in sa["releases"]):
        p.append(f"the plan's held-out subject names none of the releases that were set aside ({', '.join(sa['releases'])})")
    if pair and spec:
        try:
            for e in sf.earlier_openings(study, plan, spec, sev):
                p.append(f"the study tool's own record says this subject and window were already looked at by {e.get('study')} "
                         f"({e.get('test')}): the study would come out exploratory")
        except (KeyError, TypeError):
            pass
    finding = sf.attached_finding(sev) if hasattr(sf, "attached_finding") else None
    lead_shas = {e["data"][k] for e in ev if e["kind"] == "lead.recorded" for k in ("json_sha", "md_sha")}
    for e in sev:
        if e["kind"] == "finding.attached" or (finding is not None and e is finding):
            sha = e["data"].get("sha") or e["data"].get("sha256")
            f = study.d / str(e["data"].get("file") or e["data"].get("path") or "")
            text = f.read_text(errors="replace") if f.is_file() else ""
            if sha in lead_shas or LEAD_STATUS in text or BANNER[:40] in text:
                p.append("the finding attached to the study is the exploration's lead: a lead is never a finding")
    return p


def cmd_check_study(x: Exploration, a) -> None:
    problems = study_problems(x, Path(a.study))
    for q in problems:
        print("check-study:", q)
    if problems:
        raise Refused(f"{len(problems)} problem(s): the study does not keep the fence this exploration set")
    print("check-study: PASS. The study was started from the hand-over, its held-out data is inside what the exploration "
          "set aside, and none of it was explored.")


def cmd_curation_list(x: Exploration, a) -> None:
    ev = x.events()
    start = x.started()
    notes = []
    for e in open_notes(ev):
        notes.append({"id": e["data"]["id"], "at": e["at"], "by": e["actor"], "kind": e["data"]["kind"], "about": e["data"]["about"],
                      "text": e["data"]["text"], "evidence": e["data"].get("evidence"),
                      "route": "draft a concept at status draft for the steward's queue, link it to the concept that already says it, or decline it with a reason"})
    lead = last(ev, "lead.recorded")
    sha = write_json(x.d / "curation-list.json", {
        "exploration": start["data"]["id"], "generated": sf.now(), "open_notes": len(notes), "notes": notes,
        "lead": {"file": "lead.json", "version": lead["data"]["version"], "status": LEAD_STATUS} if lead else None,
        "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}",
        "contract": "the curating agent drafts at status draft with its own generated event; it never merges and never "
                    "signs. A lead is never drafted as a finding: what may be drafted from it is its pitfalls and what it "
                    "learned about the data, each marked as seen while exploring"})
    print(f"curation list ({WAY}): {len(notes)} open note(s); curation-list.json sha256 {sha[:12]}")


def cmd_resolve(x: Exploration, a) -> None:
    ev = x.events()
    if a.disposition not in DISPOSITIONS:
        raise Refused(f"the disposition is one of {DISPOSITIONS}")
    if a.note not in {e["data"]["id"] for e in open_notes(ev)}:
        raise Refused(f"{a.note} is not an open note of this exploration")
    if not last(ev, "exploration.ended"):
        raise Refused("this exploration has not ended: its notes can still change and its lead can still be revised after a "
                      "review. The curating agent waits until `status` says the exploration has ended (stage `learn`, "
                      "`hand-over` or `ended`), then resolves each note")
    if a.disposition != "declined" and not a.ref:
        raise Refused("a drafted or linked note names the draft or the concept (`--ref`)")
    if a.disposition == "declined" and not str(a.comment or "").strip():
        raise Refused("a declined note says why (`--comment`)")
    x.add(a.by, "note.resolved", {"id": a.note, "disposition": a.disposition, "ref": a.ref, "comment": a.comment})
    print(f"{a.note}: {a.disposition} ({WAY})")


def stage_of(x: Exploration) -> dict:
    ev = x.events()
    if not ev:
        return {"way": WAY, "stage": "set-aside", "who": "analysis agent",
                "does": "decide what will not be looked at and start the exploration (explore.py start)"}
    start = ev[0]["data"]
    lead, ended, over = last(ev, "lead.recorded"), last(ev, "exploration.ended"), last(ev, "handed.over")
    verdict = last(ev, "review.verdict")
    counts = {"looks": count(ev, "look.run"), "looks_failed": sum(1 for e in ev if e["kind"] == "look.run" and e["data"]["exit_code"] != 0),
              "looks_refused_at_the_fence": count(ev, "look.refused"), "choices": count(ev, "choice.recorded"),
              "knowledge_read": count(ev, "knowledge.read"), "listed_and_not_read": len(listed_not_read(ev)),
              "open_notes": [e["data"]["id"] for e in open_notes(ev)]}
    if count(ev, "reviewer.named"):
        counts["reviewers_named"] = sorted({e["data"]["reviewer"] for e in ev if e["kind"] == "reviewer.named"})
    if lead and count(ev, "lead.corrected"):
        counts["wording_corrections_to_the_latest_lead"] = sum(1 for e in ev if e["kind"] == "lead.corrected" and e["seq"] > lead["seq"])
    if breached(ev) and not ended:
        here = {"stage": "spoiled", "who": "analysis agent", "does": "set-aside data reached the exploration: end it as a stop and say so"}
    elif not last(ev, "knowledge.listed"):
        here = {"stage": "read-what-is-known", "who": "analysis agent", "does": "list and read the knowledge that bears on the question (explore.py known, read)"}
    elif ended:
        if ended["data"]["outcome"] == "lead" and not over:
            here = {"stage": "hand-over", "who": "coordinating agent", "does": "hand the lead to the confirming way (explore.py hand-over), or leave it"}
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
    elif not lead:
        here = {"stage": "explore", "who": "analysis agent", "does": "look, record choices and notes, then write up the lead or end as a note, a method or a stop"}
        if not reviewers(ev, len(ev)):
            here["before_a_lead"] = ("the coordinating agent names the reviewer (explore.py reviewer); `lead` is refused until "
                                     "a reviewer is named")
    elif not verdict or verdict["seq"] < lead_on_file(ev)["seq"]:
        here = {"stage": "review", "who": "review agent", "does": "pick holes in the lead (explore.py review)",
                "not_yet": "the analysis agent does not `end`, and the curating agent does not `resolve`, until the latest lead is reviewed"}
    else:
        said = so_what_now(ev)
        answer = said["data"]["answer"] if said else None
        if answer == "worth-confirming":
            here = {"stage": "revise-or-end", "who": "analysis agent", "last_review": verdict["data"]["verdict"],
                    "does": "a person said the lead is worth confirming: end the exploration on it (explore.py end --outcome lead), or "
                            "revise it (a new version is reviewed and answered again)",
                    "not_yet": "the curating agent waits for the end"}
        elif answer == "try-instead":
            here = {"stage": "explore", "who": "analysis agent", "next_question": said["data"]["direction"],
                    "does": "a person asked for another direction: explore it, then write up a new version of the lead, which is reviewed and answered again"}
        elif answer == "needs-an-expert":
            here = {"stage": "so-what", "who": "people", "waiting_for": said["data"]["expertise"],
                    "does": "the lead waits for a person with this expertise; their so what on the same lead decides"}
        else:
            here = {"stage": "so-what", "who": "people", "last_review": verdict["data"]["verdict"],
                    "does": "a person says whether the reviewed lead is worth confirming (explore.py so-what; on the platform, a comment on "
                            "the tracking issue). The coordinating agent asks them, and may have the question drafted (explore.py ask-so-what)",
                    "not_yet": "no agent ends the exploration as a lead, or hands it over, before a person says it is worth confirming"}
        if said:
            here["so_what"] = so_what_in_words(ev, said, so_what_ask_now(x, said))
    if lead:
        counts["lead_json_sha256"] = lead_on_file(ev)["data"]["json_sha"]
    if lead:
        counts["overclaiming"] = sf.flags_in_words(lead_overclaiming(x, ev))[:20]
    given = [e for e in ev if e["kind"] == "so-what.recorded"]
    if given:
        counts["so_whats"] = [{"seq": e["seq"], "answer": e["data"]["answer"], "by": e["actor"], "of_lead_version": e["data"]["of_lead_version"],
                               "standing": so_what_standing(ev, e, so_what_ask_now(x, e)),
                               **({"last_checked": so_what_last_checked(ev, e)} if so_what_last_checked(ev, e) else {})} for e in given]
    counts["looks_by_fence"] = fence_counts(ev)
    if sessions_of(ev):
        counts["sessions"] = sessions_of(ev)
        counts["sessions_say"] = ("a session logs each saved version and never a cell run; nothing a session showed is quotable until "
                                  "its final notebook has run as a look")
    counts["working_data_declared"] = (start["set_aside"].get("working") or {}).get("places") or []
    counts["fit"] = " ".join(sf.fit_in_words(last(ev, "fit.noted"))[:2])
    return {"way": WAY, "exploration": start["id"], "question": start["question"], **here, **counts,
            "models_recorded": {"by_actor": sf.models_recorded(ev), "note": "declared by whoever called the tool; nothing proves which model answered"},
            "set_aside": {k: start["set_aside"].get(k) for k in ("how", "window", "sites", "releases", "cut_off")},
            "says": "nothing here is a finding; an exploration ends in a lead, a note, a method or a stop"}


def cmd_status(x: Exploration, a) -> None:
    print(json.dumps(stage_of(x), indent=1))


def check_log(x: Exploration, posted: list | None = None) -> list:
    try:
        ev = x.events()
        p = x._chain(ev)
    except Refused as r:
        return [str(r)]
    if p:
        return [q.replace("study log", "exploration log") for q in p]
    if not ev or ev[0]["kind"] != "exploration.started":
        return ["the log does not begin with the start of an exploration"]
    start = ev[0]
    sa = start["data"]["set_aside"]
    p += [f"event {e['seq']} ({e['kind']}) does not say it is exploring" for e in ev if e["data"].get("way") != WAY]
    p += [f"event {e['seq']} ({e['kind']}) was written by an agent and names no model: every event an agent writes records the model that wrote it"
          for e in ev if str(e["actor"]).startswith("agent:") and not e.get("model")]
    try:
        on_file = json.loads(x.set_aside_path.read_text()).get("set_aside")
    except (OSError, ValueError):
        on_file = None
    if on_file != sa:
        p.append("set-aside.json is not what the log says was set aside")
    if sf.sha_file(x.d / "request.md") != start["data"]["request"]["sha"]:
        p.append("request.md is not the request the exploration was started with")
    mark = f"{start['seq']}:{start['hash']}"
    mine = [ln for ln in record_lines(x.record()) if ln.get("started") == mark]
    if not any(ln.get("kind") == "explored" and ln.get("key") == subject_key(sa["subject"]) for ln in mine):
        p.append("the record of what has been opened does not hold this exploration's explored line")
    if sa["how"] != "nothing" and not any(ln.get("kind") == "set-aside" and ln.get("set_aside", {}).get("window") == sa.get("window") for ln in mine):
        p.append("the record of what has been opened does not hold what this exploration set aside")
    for e in ev:
        d = e["data"]
        if e["kind"] == "look.run":
            if sf.sha_file(x.d / f"receipts/{d['id']}.json") != d["receipt_sha"]:
                p.append(f"the receipt of {d['id']} is missing or was changed")
            if sf.sha_file(x.d / f"receipts/{d['id']}.out.txt") != d["output_sha"]:
                p.append(f"the output of {d['id']} is missing or was changed")
        elif e["kind"] == "review.verdict" and sf.sha_file(x.d / d["file"]) != d["sha"]:
            p.append(f"review {d['n']} ({d['file']}) is missing or was changed")
        elif e["kind"] == "note.raised" and sf.sha_file(x.d / "notes" / f"{d['id']}.json") != d["sha"]:
            p.append(f"{d['id']} is missing or was changed (the log keeps its words)")
        elif e["kind"] == "so-what.asked" and sf.sha_file(x.d / d["file"]) != d["sha"]:
            p.append(f"the so-what question {d['file']} is missing or was changed")
        elif e["kind"] == "session.saved" and sf.sha_file(x.d / d["file"]) != d["sha256"]:
            p.append(f"version {d['version']} of {d['session']} ({d['file']}) is missing or was changed")
    for e in ev:
        if e["kind"] == "look.run":
            for fig in e["data"].get("figures") or []:
                if sf.sha_file(x.d / fig["file"]) != fig["sha256"]:
                    p.append(f"the figure {fig['file']} of {e['data']['id']} is missing or was changed")
            if e["data"].get("err_sha") and sf.sha_file(x.d / f"receipts/{e['data']['id']}.err.txt") != e["data"]["err_sha"]:
                p.append(f"the standard error of {e['data']['id']} is missing or was changed")
    lead = lead_on_file(ev)
    if lead:
        for name, key in (("lead.json", "json_sha"), ("lead.md", "md_sha")):
            if sf.sha_file(x.d / name) != lead["data"][key]:
                p.append(f"{name} is not the lead the log recorded")
    over = last(ev, "handed.over")
    if over and sf.sha_file(x.d / "hand-over/request.md") != over["data"]["request_sha"]:
        p.append("hand-over/request.md is not what was handed over")
    p += [f"set-aside data is in the workspace ({q})" for q in set_aside_present(sa)]
    p += ipynb_problems(x.d)
    p += [f"set-aside data reached the exploration at {e['data']['look']}: {'; '.join(e['data']['what'][:2])}" for e in breached(ev)]
    for mark in posted or []:
        seq, _, h = str(mark).partition(":")
        if not (seq.isdigit() and int(seq) < len(ev) and ev[int(seq)]["hash"] == h):
            p.append(f"the log does not contain the posted fingerprint {mark}")
    _tracked, committed = x.committed_log()
    if committed is not None and not x.log.read_text().startswith(committed):
        p.append("the exploration log is not the log that was last committed with more added to it: it was rewritten or cut "
                 "short since the commit. A log is only ever added to")
    return p


def remarks(ev: list) -> list:
    """Where a log that checks out departs from the order the tool now holds. Such a log was written before the tool
    refused these things; it is kept as it was written and stays readable, and the remark says what a reader should know."""
    r = []
    ended = last(ev, "exploration.ended")
    early = [e for e in ev if e["kind"] == "note.resolved" and (not ended or e["seq"] < ended["seq"])]
    if early:
        r.append(f"{len(early)} note(s) were resolved (events {early[0]['seq']} to {early[-1]['seq']}) before the exploration had ended"
                 + ("" if reviewed([e for e in ev if e["seq"] < early[0]["seq"]]) or not last(ev[:early[0]["seq"]], "lead.recorded")
                    else ", and before the latest lead of that moment had been reviewed")
                 + ". The tool now refuses that: the curating agent waits for the end")
    if ended and ended["data"]["outcome"] == "lead" and not reviewed([e for e in ev if e["seq"] < ended["seq"]]):
        r.append("the exploration ended as a lead before its latest lead had been reviewed. The tool now refuses that")
    merged = [e["data"]["id"] for e in ev if e["kind"] == "look.run" and e["data"].get("streams") != "separate"]
    if merged:
        r.append(f"{len(merged)} look(s) ({merged[0]} to {merged[-1]}) were logged when the tool kept standard error inside a look's output, "
                 "so a launcher's `warning:` lines may stand in their outputs. `recheck` compares such a look with those lines set aside")
    open_ = [q["id"] for q in sessions_of(ev) if not q["ended"]]
    if open_:
        r.append(f"{', '.join(open_)} has a start and no end in the log: the tool was stopped while the session was open, so its last "
                 "saves may not be logged. Nothing it showed is quotable unless its notebook ran as a look")
    if any(e["kind"] == "look.run" for e in ev) and not last(ev, "knowledge.read"):
        r.append("looks were run with no page recorded as read. The tool now refuses the first look until a `read` is recorded")
    return r


def cmd_check_log(x: Exploration, a) -> None:
    problems = check_log(x, a.anchor)
    for q in problems:
        print("check-log:", q)
    if problems:
        raise Refused(f"{len(problems)} problem(s): the exploration log or its files do not check out")
    ev = x.events()
    for q in remarks(ev):
        print("check-log: remark (the log is kept as it was written):", q)
    print(f"check-log: PASS ({WAY}; {len(ev)} events, fingerprint {ev[-1]['seq']}:{ev[-1]['hash']}). As with the study log, "
          "a rewritten log shows only against a fingerprint posted outside the workspace or, in git, against the last commit and no "
          "earlier one: a log rewritten and then committed again passes this check.")


README_PARTS = ("**What it computes.**", "**On what inputs.**", "**Known limits.**")  # what the agent's README of a promoted method says
KNOWN_ANSWER_TESTS = """# /// script
# requires-python = ">=3.11"
# dependencies = DEPENDENCIES
# ///
\"\"\"Known-answer tests of the promoted method NAME, written by `explore.py promote`.

Each case is a look of the exploration the method came from: the files it was given and the output its script
printed. This runs the script on each case's files, in a folder of its own, and compares what it prints with what
the look printed, byte for byte. The checksum of every case file is written below, so a case changed after the
promotion fails here, and the lock that binds this file binds the cases with it.

  uv run known_answer_tests.py [--out RECEIPT.json]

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
        folder = HERE / "known-answers" / case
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
        results.append({"case": case, "passed": same, "why": "" if same else f"exit {done.returncode}; the output differs from what the look printed"})
    passed = sum(r["passed"] for r in results)
    receipt = {"method": NAME_JSON, "script_sha256": sha(SCRIPT), "cases": len(results), "passed": passed, "results": results}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(receipt, indent=1) + "\\n")
    for r in results:
        print(("pass  " if r["passed"] else "FAIL  ") + r["case"] + (f": {r['why']}" if r["why"] else ""))
    good = bool(results) and passed == len(results)
    print(f"known-answer tests of NAME: {'PASS' if good else 'FAIL'} ({passed} of {len(results)})")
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
    """Why a look's inputs are not the exploration's working data as it stood, or None: under a release set aside, a working
    file that is not the file the start bound, by checksum, and any input that holds a date past the cut-off or rows the
    tool cannot date. A promoted method's cases are working data and never what was set aside (A4-07)."""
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
    """A look's script that proved useful becomes a method: copied under methods/<name>/, with the exploration's runs of it as its
    first known-answer cases, the agent's README, a test file the study tool can run, and where it came from. It is a change
    to the factory: `sf.py log-change` records it with a prediction, and `check_factory.py` validates it."""
    ev = x.events()
    start = x.started()
    if breached(ev):
        raise Refused("this exploration is spoiled (set-aside data reached it); nothing from it becomes a method")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", str(a.name or "")):
        raise Refused("`--name` names the method: lower-case letters, digits and hyphens, such as gain-with-intercept")
    e = next((e for e in ev if e["kind"] == "look.run" and e["data"]["id"] == a.look), None)
    if e is None or e["data"]["exit_code"] != 0 or not e["data"].get("ran_in"):
        raise Refused(f"{a.look} is not a look of this exploration that ran in a scratch folder and passed; a method is promoted from one that did")
    receipt = json.loads((x.d / f"receipts/{e['data']['id']}.json").read_text())
    script = Path(os.path.normpath(x.d / receipt["script"]["word"]))
    if sf.sha_file(script) != e["data"]["script_sha"]:
        raise Refused(f"the script of {a.look} is not the script that was logged; nothing is promoted")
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
    runs = [r for r in ev if r["kind"] == "look.run" and r["data"]["script_sha"] == e["data"]["script_sha"] and r["data"]["exit_code"] == 0
            and r["data"].get("ran_in")]
    sa = start["data"]["set_aside"]
    left_out = {r["data"]["id"]: why for r in runs for why in [not_working_data(x, sa, r["data"]["ran_in"].get("placed") or [])] if why}
    if a.look in left_out:
        raise Refused(f"{a.look} was given what is not the exploration's working data as it stood ({left_out[a.look]}); nothing is promoted")
    runs = [r for r in runs if r["data"]["id"] not in left_out]
    dest.mkdir(parents=True)
    try:
        shutil.copyfile(script, dest / script.name)
        cases = {}
        for r in runs:
            how, lid = r["data"]["ran_in"], r["data"]["id"]
            folder = dest / "known-answers" / lid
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
                shutil.copyfile(src, folder / "inputs" / f["at"])
                inputs.append(f["at"])
            out = (x.d / f"receipts/{lid}.out.txt").read_text()
            if sf.sha_text(out) != r["data"]["output_sha"]:
                raise Refused(f"the output of {lid} is not what was logged; nothing is promoted")
            (folder / "expected.out.txt").write_text(out.split("\n", 1)[1] if out.startswith(f"[{WAY}: output of {lid}]\n") else out)
            words = how["argv_as_run"]
            (folder / "case.json").write_text(json.dumps({"look": lid, "why": r["data"]["why"], "args": words[words.index(at_script) + 1:],
                                                          "inputs": inputs, "from_exploration": start["data"]["id"]}, indent=1) + "\n")
            cases[lid] = {rel.relative_to(folder).as_posix(): sf.sha_file(rel) for rel in sorted(folder.rglob("*")) if rel.is_file()}
        test = (KNOWN_ANSWER_TESTS.replace("DEPENDENCIES", json.dumps(inline_dependencies(script))).replace("SCRIPT_NAME", repr(script.name))
                .replace("CASE_SHAS", json.dumps(cases, indent=1, sort_keys=True)).replace("NAME_JSON", json.dumps(a.name)).replace("NAME", a.name))
        (dest / "known_answer_tests.py").write_text(test)
        provenance = (f"\n\n## Where it came from\n\nPromoted by {a.by}" + (f" (model {x.model} as declared)" if x.model else "")
                      + f" from {start['data']['id']} ({WAY}), the script of {a.look} (sha256 {e['data']['script_sha']}). Its first known-answer "
                      f"cases are the {len(cases)} look(s) of that exploration that ran it: {', '.join(sorted(cases))}. They hold the exploration's "
                      "working data, never data it set aside. `known_answer_tests.py` runs them; a confirming study that uses this method runs "
                      "it as a rehearsal, and the study tool refuses its tests and its lock until that passes. A lead is not a finding, and "
                      "neither is a method: it is a tool that worked here.\n")
        (dest / "README.md").write_text(readme.rstrip() + provenance)
        method = {"promoted": True, "name": a.name, "script": {"file": script.name, "sha256": e["data"]["script_sha"]},
                  "tests": {"file": "known_answer_tests.py", "sha256": sf.sha_file(dest / "known_answer_tests.py")},
                  "readme": {"file": "README.md", "sha256": sf.sha_file(dest / "README.md")},
                  "from": {"exploration": start["data"]["id"], "look": a.look, "looks": sorted(cases), "log_fingerprint": f"{ev[-1]['seq']}:{ev[-1]['hash']}"},
                  "cases": cases, "by": a.by, "model": x.model, "at": sf.now(),
                  "change_log": "a promotion is a change to the factory: record it with `sf.py log-change`, naming methods/" + a.name + ", with a prediction"}
        (dest / "method.json").write_text(json.dumps(method, indent=1, sort_keys=True) + "\n")
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    x.add(a.by, "method.promoted", {"name": a.name, "folder": os.path.relpath(dest, x.d), "look": a.look, "cases": sorted(cases),
                                    "script_sha": e["data"]["script_sha"], "method_json_sha": sf.sha_file(dest / "method.json"),
                                    **({"left_out": left_out} if left_out else {})})
    print(f"promoted {a.look} to the method {a.name} ({WAY}): {dest} with {len(cases)} known-answer case(s)"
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
    """Write who did each step of this exploration, drawn from its log, as contribution.md and contribution.json: a paragraph
    a scientist can paste into a paper, and what the log cannot show."""
    ev = x.events()
    start = x.started()
    fresh = (start["data"]["set_aside"].get("fresh_data") or {})
    model = None
    with contextlib.suppress(OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError):
        model = yaml.safe_load(Path(fresh["file"]).read_text())["proposed"]["model"]
    extra = [{"kind": "fresh-data.proposed", "actor": fresh["proposed_by"], "model": model, "data": {}}] if fresh.get("proposed_by") else []
    live = {e["hash"]: v for e in ev if e["kind"] == "so-what.recorded" for v in [so_what_ask_now(x, e)] if v}
    c = sf.contribution([(f"the exploration {start['data']['id']}", ev)], sf.roles_of(sf.FACTORY), extra, live)
    lines = sf.contribution_lines(c, f"{start['data']['id']} ({WAY}; a lead, not a finding)")
    if not getattr(a, "print_only", False):  # --print-only: the same statement, and no file written (the factory server's read tool)
        (x.d / "contribution.md").write_text("\n".join(lines))
        write_json(x.d / "contribution.json", c)
    print("\n".join(lines))


def cmd_fingerprint(x: Exploration, a) -> None:
    ev = x.events()
    if not ev:
        raise Refused("the exploration is not started")
    print(f"{ev[-1]['seq']}:{ev[-1]['hash']}")


# ---- the self-test --------------------------------------------------------
def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/explore.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        p = sub.add_parser(name, allow_abbrev=False)  # no option is taken by its first letters: `--b` is not `--by`
        p.add_argument("--exploration", required=True, help="the exploration directory")
        if by in args:
            args = (*args, model, cost)
        for names, kw in args:
            p.add_argument(*names, **kw)
        p.set_defaults(fn=fn)
        return p

    by = (["--by"], {"required": True, "help": "who acts: agent:<id> (or human:<id> for a person exploring)"})
    model = (["--model"], {"default": None, "help": "the model that acts, when an agent does: required with --by agent:<id>, declared by "
                                                    "the caller and recorded in the event; a person's event needs none"})
    cost = (["--cost"], {"default": None, "help": "optional, for an agent's event: what its step cost, as NAME=NUMBER pairs ("
                                                  + ", ".join(sf.COST_KEYS) + "), declared by the caller like the model and proven by nothing"})
    add("start", cmd_start, by, (["--id"], {"required": True}), (["--question"], {"required": True}),
        (["--request"], {"required": True, "help": "the request, in the scientist's own words; bound by checksum"}),
        (["--subject"], {"required": True, "help": "key=value,key=value: what the data is about. The keys are yours to choose "
                                                   "(reach_id, gauge, product); a later plan's `pair` must carry the same keys and values, "
                                                   "and they are matched through case and spacing, not through other spellings"}),
        (["--boundary-from"], {"action": "append", "default": None, "dest": "boundary_from",
                               "help": "a knowledge page the boundary of the set-aside was read from; repeatable. Only knowledge is "
                                       "read before data is set aside, never data"}),
        (["--how"], {"default": None, "help": "how the data is held out: " + "; ".join(HOW)}),
        (["--set-aside-window"], {"default": None, "help": "START:END, or START: for a window that stays open"}),
        (["--set-aside-sites"], {"default": None, "help": "site identifiers, separated by commas"}),
        (["--set-aside-release"], {"action": "append", "default": None, "help": "a release, collection or record name; repeatable"}),
        (["--release-cut-off"], {"default": None, "dest": "release_cut_off",
                                 "help": "with a new release: the last date of the data as it stands; the start binds the working data by "
                                         "checksum and a look at a file that changed or holds a later date is refused"}),
        (["--set-aside-path"], {"action": "append", "default": None, "help": "where the set-aside data would land if fetched; repeatable"}),
        (["--nothing-set-aside"], {"default": None, "help": "the reason nothing can be set aside; such an exploration hands nothing over"}),
        (["--fresh-data"], {"default": None, "dest": "fresh_data",
                            "help": "the proposal of the fresh data (tools/fresh_data.py propose) that this start sets aside; required for a random set aside"}),
        (["--why"], {"default": None, "help": "why this is the data to set aside"}),
        (["--working"], {"default": None, "help": "what will be explored, in words"}),
        (["--working-data"], {"action": "append", "default": None, "dest": "working_data",
                              "help": "a file or a folder outside the exploration that holds the data to explore; repeatable. A look "
                                      "is given the exploration's own files and files in these places, and nothing else"}),
        (["--working-window"], {"default": None, "help": "START:END of the data that will be explored"}),
        (["--time-keys"], {"default": None, "help": "the keys under which a data file carries its times (default: " + ",".join(TIME_KEYS) + ")"}),
        (["--studies"], {"default": None, "help": "the folder of confirming studies, where the record is (default: ../../studies from the exploration)"}))
    add("fit", cmd_fit, by, (["--file"], {"required": True, "help": "the fit note (YAML): " + ", ".join(sf.FIT_KEYS)}))
    add("promote", cmd_promote, by, (["--look"], {"required": True, "help": "the look whose script becomes a method, such as LOOK-002"}),
        (["--name"], {"required": True, "help": "the method's name: lower-case letters, digits and hyphens"}),
        (["--readme"], {"required": True, "help": "the README you wrote: " + ", ".join(README_PARTS)}),
        (["--methods"], {"required": True, "help": "the methods folder of the repository, such as methods"}))
    add("known", cmd_known, by, (["--wiki", "--bundle"], {"dest": "bundle", "action": "append", "default": None,
                                                         "help": "a wiki: a directory of Markdown pages; repeatable"}),
        (["--factory"], {"default": None, "help": "a definition: every knowledge base it declares, each recorded with its commit"}),
        (["--drafts"], {"action": "append", "default": None, "help": "a queue of drafted pages, listed as drafts; repeatable"}),
        (["--question"], {"default": None}), (["--tag"], {"action": "append", "default": None}))
    add("read", cmd_read, by, (["--concept"], {"required": True, "help": "the page: the path `known` printed for it, its path below the wiki, or the file"}),
        (["--takes"], {"required": True, "help": "what this concept rules in, rules out or warns about, for this question"}),
        (["--depth"], {"default": "whole", "help": "whole (the default) or skimmed: a page that came in on a stray word may be skimmed, and the lead says so"}))
    look = add("look", cmd_look, by, (["--why"], {"required": True, "help": "what this look is trying to find out"}),
               (["--also-reads"], {"action": "append", "default": None, "dest": "also_reads",
                                   "help": "a file the script reads without the command naming it (a helper it imports, a "
                                           "settings file); repeatable. It is read by the fence, put in the look's scratch "
                                           "folder and pinned by checksum like a named file"}),
               (["--export"], {"default": None, "help": "html: for a marimo notebook, its page exported after the run, inside the fence, "
                                                        "kept as a figure by checksum"}))
    look.add_argument("argv", nargs=argparse.REMAINDER, help="-- LAUNCHER SCRIPT [arguments], or -- uv run looks/NAME.ipynb [arguments]")
    add("session", cmd_session, by, (["--notebook"], {"required": True, "help": "the marimo notebook in the exploration, such as looks/NAME.py; "
                                                                              "made there, empty, if missing"}),
        (["--data"], {"action": "append", "default": None, "help": "a file of declared working data the notebook reads; repeatable. "
                                                                   "The notebook is given these and nothing else"}),
        (["--port"], {"default": None, "help": "the port on 127.0.0.1 (default: a free one)"}),
        (["--idle-minutes"], {"default": 60, "type": int, "dest": "idle_minutes",
                              "help": "marimo stops the server after this many minutes with no browser (default 60)"}))
    add("recheck", cmd_recheck, (["--look"], {"required": True, "help": "the look to run again, such as LOOK-003"}),
        (["--variant"], {"default": None, "help": "a script of the reviewer's own in review/, run in the look's place on the same files, "
                                                  "in its scratch folder; logged nowhere, and listed in the review"}))
    add("choice", cmd_choice, by, (["--choice"], {"required": True}), (["--alternative"], {"action": "append", "default": None}),
        (["--rests-on"], {"required": True, "dest": "rests_on"}), (["--look"], {"default": None}))
    add("note", cmd_note, by, (["--kind"], {"required": True}), (["--about"], {"required": True}), (["--text"], {"required": True}),
        (["--evidence"], {"default": None}))
    add("lead", cmd_lead, by, (["--file"], {"required": True, "help": "the lead file (YAML)"}))
    add("correct", cmd_correct, by, (["--old"], {"required": True, "help": "the words as they stand in the lead, exactly once"}),
        (["--new"], {"required": True, "help": "the words to put in their place; the numbers in them are the same"}),
        (["--why"], {"required": True, "help": "why the old words were wrong"}))
    add("reviewer", cmd_reviewer, by, (["--reviewer"], {"required": True, "help": "the name the review will come under, such as agent:review-01"}))
    add("review", cmd_review, by, (["--verdict"], {"required": True, "help": " or ".join(VERDICTS)}), (["--file"], {"required": True}),
        (["--read-lead"], {"default": None, "dest": "read_lead", "help": "the sha256 of the lead.json the reviewer read; `status` prints it"}))
    add("ask-so-what", cmd_ask_so_what, by, (["--file"], {"required": True, "help": "the question (YAML): " + ", ".join(QUESTION_KEYS) + ", and `options` if the lead sets some out"}),
        (["--read-lead"], {"required": True, "dest": "read_lead", "help": "the sha256 of the lead.json the question is about"}))
    add("so-what", cmd_so_what, by, (["--answer"], {"default": None, "help": ", ".join(SO_WHAT)}),
        (["--direction"], {"default": None, "help": "for try-instead: the direction, in words"}),
        (["--reason"], {"default": None, "help": "for not-interesting: why, in words"}),
        (["--expertise"], {"default": None, "help": "for needs-an-expert: the kind of expertise wanted"}),
        (["--read-lead"], {"default": None, "dest": "read_lead", "help": "the sha256 of the lead.json you read; `status` prints it"}),
        (["--local-practice"], {"action": "store_true", "dest": "local_practice",
                                "help": "typed at a command line, for trying the tools: the so what says it is practice"}),
        (["--record-comment"], {"default": None, "dest": "record_comment",
                                "help": "for the job that follows a comment on the platform (--by platform:github): the comment's JSON"}))
    add("verify-so-what", cmd_verify_so_what, by, (["--report-only"], {"action": "store_true", "dest": "report_only"}))
    add("end", cmd_end, by, (["--outcome"], {"required": True, "help": ", ".join(OUTCOMES)}), (["--summary"], {"required": True}),
        (["--file"], {"default": None}))
    add("hand-over", cmd_hand_over, by, (["--study-id"], {"required": True, "dest": "study_id"}),
        (["--local-practice"], {"action": "store_true", "dest": "local_practice",
                                "help": "hand over on a so what that was typed (practice); the request and the lock say so"}))
    add("check-study", cmd_check_study, (["--study"], {"required": True}))
    add("curation-list", cmd_curation_list)
    add("resolve", cmd_resolve, by, (["--note"], {"required": True}), (["--disposition"], {"required": True, "help": ", ".join(DISPOSITIONS)}),
        (["--ref"], {"default": None, "help": "for drafted: the draft's path in the queue; for linked: the page's path below the wiki"}),
        (["--comment"], {"default": None, "help": "for declined: why; for a linked note about a stale or wrong signed page: what the steward should do"}))
    add("status", cmd_status)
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
        sf.refuse_inside_a_look()
        if a.cmd == "selftest":
            return selftest()
        sf.LIVE = {}  # this command asks the platform about each so what once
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
        print("REFUSED: a file in the exploration is malformed or missing, and the tool could not read it. Run check-log to "
              f"find which (for whoever maintains the tool: {type(e).__name__}: {e})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
