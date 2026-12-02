#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""check_words: one vocabulary, and no old word drifting back.

The factory speaks one vocabulary, the scientist's, in what a person reads and in the
commands, files, log kinds, fields, agents, skills, docs and tests alike (factory
version 0.51.0). tools/vocabulary.yaml is the one map of it: for each idea, the one
word, the word a paper uses, every old spelling and what it became, what this rule
refuses (`refuse`) and the English uses of a refused word that stand (`allow`).

What it checks: every text file under the places the map lists (`checked`: the
tools, the factory, the rendered agent files, the workflows, the docs, the
examples, the methods and the wiki, AGENTS.md and README.md) holds no old word,
matched whole and in any case, in a name, a message, a comment or a page. The old
words stand in three places only: tools/vocabulary.yaml itself, the records of
factory/change-log.jsonl made before 0.51.0 (their history), and git history.
A refused word is reported with the file, the line and the word it became.

These are the `words` rule of the validator: `uv run tools/check_factory.py` runs them,
and says which failed. This file has one command of its own, its self-test.

Usage: check_words.py --selftest        every old word it claims to catch is caught
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

import yaml

MAP = "tools/vocabulary.yaml"
HISTORY = "factory/change-log.jsonl"
FIRST = (0, 51, 0)  # the factory version whose records speak the one vocabulary; the change log's records before it are history
BINARY = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".parquet", ".gz", ".zip", ".ico", ".woff", ".woff2")
LETTER = "A-Za-z"


def load(root: Path) -> dict:
    """The map: {checked, words: [{word, refuse: [regex], allow: [regex], said}]}, the patterns compiled."""
    m = yaml.safe_load((Path(root) / MAP).read_text(encoding="utf-8"))
    words = []
    for e in m.get("words") or []:
        refuse = [re.compile(rf"(?<![{LETTER}])(?:{p})(?![{LETTER}])", re.I) for p in e.get("refuse") or []]
        allow = [re.compile(rf"(?<![{LETTER}])(?:{p})(?![{LETTER}])", re.I) for p in e.get("allow") or []]
        if refuse:
            words.append({"word": str(e.get("word")), "was": str(e.get("was")), "refuse": refuse, "allow": allow})
    every = re.compile("|".join(rx.pattern for w in words for rx in w["refuse"]) or "(?!)", re.I)
    return {"checked": [str(c) for c in m.get("checked") or []], "words": words, "any": every}


def version_of(record: dict) -> tuple:
    v = str(((record or {}).get("context") or {}).get("definition_version") or "0")
    return tuple(int(x) for x in re.findall(r"\d+", v.split("+")[0])[:3]) or (0,)


def files_of(root: Path, checked: list) -> list:
    """The text files under the checked places, as paths from the root, sorted; bytecode and hidden folders below them skipped."""
    out = []
    for c in checked:
        p = root / c
        if p.is_file():
            out.append(c)
        elif p.is_dir():
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not (d.startswith(".") and d not in (".claude", ".github")))
                for f in sorted(filenames):
                    rel = (Path(dirpath) / f).relative_to(root).as_posix()
                    if not rel.endswith(BINARY) and not rel.endswith((".pyc", ".pyo")):
                        out.append(rel)
    return sorted(set(out))


def found_in(line: str, words: list) -> list:
    """[(old word as written, the one word)] in one line: each refused match that no allowed use covers."""
    out = []
    line = ESCAPE.sub("  ", line)  # an escape of a regular expression (a word boundary, a space) is no letter: the word after it is whole
    if isinstance(words, dict):  # the map as load() gives it: a line with no refused word at all is passed over at once
        if not words["any"].search(line):
            return out
        words = words["words"]
    for w in words:
        # an English use stands only as words: not as part of a name (after `.`, `_`, `/`, `-`, a quote or a bracket)
        allowed = [(m.start(), m.end()) for a in w["allow"] for m in a.finditer(line)
                   if " " not in a.pattern or m.start() == 0 or line[m.start() - 1] not in "._/-[$"]
        for rx in w["refuse"]:
            for m in rx.finditer(line):
                if not any(s <= m.start() and m.end() <= e for s, e in allowed):
                    out.append((m.group(0), w["word"]))
    return out


def problems(root: Path) -> list:
    """Every old word in the checked files, one sentence each; empty when the vocabulary holds."""
    root = Path(root)
    if not (root / MAP).is_file():
        return [f"{MAP} is missing: it is the one map of the vocabulary this rule reads"]
    m = load(root)
    out = []
    for rel in files_of(root, m["checked"]):
        if rel == MAP:
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        key = (rel == HISTORY, m["any"].pattern, text)
        if key not in SEEN:  # the same text is read once per process: the validator's self-test reads many copies of one tree
            SEEN[key] = found_in_text(text, m, rel == HISTORY)
        out += [f"{rel}:{n}: the old word `{old}`; the one word is now: {new} ({MAP})" for n, old, new in SEEN[key]]
    return out


SEEN = {}


def found_in_text(text: str, m: dict, history: bool) -> list:
    """[(line number, old word, the one word)] in a file's text; in the change log, records before 0.51.0 are passed over."""
    out = []
    if not m["any"].search(WRAP.sub(" ", ESCAPE.sub("  ", text))):  # most files hold no old word at all, on a line or across two
        return out
    lines, skip = text.splitlines(), set()
    for n, line in enumerate(lines, 1):
        if history:
            try:
                if version_of(json.loads(line)) < FIRST:
                    skip.add(n)
                    continue
            except (ValueError, AttributeError):
                pass
        out += [(n, old, new) for old, new in found_in(line, m)]
    for n in range(1, len(lines)):  # a word wrapped onto the next line, in prose, a comment or a string carried on
        if n in skip or n + 1 in skip:
            continue
        a, b = lines[n - 1].rstrip().rstrip('"').rstrip(), CARRIED.sub("", lines[n])
        joined, cut = a + " " + b, len(a)
        if any(x.start() < cut < x.end() for x in m["any"].finditer(joined, max(0, cut - 60), cut + 60)):
            whole = {(o, w) for o, w in found_in(a, m) + found_in(b, m)}
            out += [(n, old, new) for old, new in found_in(joined, m) if (old, new) not in whole and " " in old.strip()]
    return out


ESCAPE = re.compile(r"\\[bBdDsSwWnt]")
WRAP = re.compile(r"[ \t]*\"?\s*\n\s*(?:#\s*|\+\s*)?[rf]?\"?")  # a line break inside a sentence: a comment, a string carried on
CARRIED = re.compile(r"^\s*(?:#\s*|\+\s*|//\s*)?(?:[rfb]?\")?")


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/check_words.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--selftest", action="store_true", required=True, help="the rule tests itself; the rule is run by tools/check_factory.py")
    ap.parse_args()
    return selftest(Path(__file__).resolve().parent.parent)


if __name__ == "__main__":
    sys.exit(main())
