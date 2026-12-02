#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""check_words: one vocabulary, and no old word drifting back.

The factory speaks one vocabulary, the scientist's, in what a person reads and in the
commands, files, log kinds, fields, agents, skills, docs and tests alike (factory
version 0.51.0). tools/vocabulary.yaml is the one map of it: for each idea, the one
word, the word a paper uses, every old spelling and what it became, and what this
rule refuses.

What it checks, in two parts:
  old names   the old spellings of the factory's commands, log kinds, fields, files
              and identifiers (`names` in the map: the old command that registered a
              plan, the old log kinds, the old identifiers of an analysis, the
              sandbox's old file), which are never English. They are refused in
              every text file of the places the map lists (`checked`), a group's
              wiki and methods too.
  old words   the old words as English (`refuse`, every old word of each idea, in any
              sentence). They are refused only in the files the factory ships: its
              tools, its factory folder and the rendered agent files in every
              repository (`shipped`), and its docs, examples, workflows, built-in
              methods, AGENTS.md and README.md in the factory's own repository alone
              (`home`: its factory.yaml has the factory's name and it holds no
              factory-pin.yaml, which a group's copy carries). A group's own pages,
              methods, docs and README are never read for them: everyday English in
              a group's field is theirs to write.
A word is matched whole and in any case, on a line or wrapped onto the next; the uses of
a word that stand are the map's `allow`. The old words stand in three places only:
tools/vocabulary.yaml itself, the records of factory/change-log.jsonl made before 0.51.0
(their history), and git history. Each one refused is reported with the file, the line
and what it is called now.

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
import bisect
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


def load(root: Path) -> dict:
    """The map, its patterns compiled: {checked, shipped, home, home_name, words: [{word, names, refuse, allow, said}], key}. Each
    pattern of `names` and `refuse` comes with its anchor, the longest run of plain letters it cannot match without, so that a
    line holding none of the anchors is passed over without a regular expression."""
    text = (Path(root) / MAP).read_text(encoding="utf-8")
    if text in MAPS:  # one map is compiled once per process
        return MAPS[text]
    m = yaml.safe_load(text)

    def whole(p: str) -> re.Pattern:
        return re.compile(rf"(?<![{LETTER}])(?:{p})(?![{LETTER}])", re.I)

    words = []
    for e in m.get("words") or []:
        said = {}  # an old spelling, in lower case, and what it became, so that the message can say it
        for k in ("renames", "prose", "prose_after"):
            for o, n in (e.get(k) or {}).items():
                said.setdefault(str(o).lower(), str(n))
        w = {"word": str(e.get("word")), "said": said, "allow": [whole(p) for p in e.get("allow") or []],
             "names": [(whole(p), anchor(p), bool(re.search(r"[ \[]|\\s|\\S", p))) for p in e.get("names") or []],
             "refuse": [(whole(p), anchor(p), bool(re.search(r"[ \[]|\\s|\\S", p))) for p in e.get("refuse") or []]}
        if w["names"] or w["refuse"]:
            words.append(w)
    MAPS[text] = {"checked": [str(c) for c in m.get("checked") or []], "shipped": [str(c) for c in m.get("shipped") or []],
                  "home": [str(c) for c in m.get("home") or []], "home_name": str(m.get("home_name") or ""), "words": words, "key": text}
    return MAPS[text]


MAPS = {}


LETTER = "A-Za-z"


def anchor(p: str) -> str | None:
    """The longest run of plain characters, in lower case and without a space, that every match of the pattern holds: read
    outside every group, and ending before a character the pattern makes optional. None when there is none."""
    runs, run, depth, i = [], "", 0, 0
    while i < len(p):
        c = p[i]
        nxt = p[i + 1] if i + 1 < len(p) else ""
        if c == "\\" and nxt in ".-/:'`_" and depth == 0:
            ch, i = nxt, i + 2
        elif c.isalnum() or c in "_-/:'`.":
            ch, i = (c if c != "." else None), i + 1
        else:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            elif c == "[":
                i = p.index("]", i)
            elif c == "|" and depth == 0:
                return None  # an alternation at the top: no one run is needed
            runs.append(run)
            run, i = "", (i + 2 if c == "\\" else i + 1)
            continue
        if depth or ch is None:
            runs.append(run)
            run = ""
            continue
        if i < len(p) and p[i] in "?*{":
            runs.append(run)
            run = ""
            continue
        run += ch
    runs.append(run)
    best = max(runs, key=len, default="")
    return best.lower() if len(best) >= 3 else None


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


def is_home(root: Path, m: dict) -> bool:
    """Whether this is the factory's own repository: its factory.yaml carries the factory's name, and it holds no
    factory-pin.yaml (the pin a group's copy carries, docs/CREATE-A-FACTORY.md). Only there are the docs, the examples,
    the workflows, the built-in methods, AGENTS.md and README.md the factory's own."""
    if (root / "factory-pin.yaml").exists() or not m["home_name"]:
        return False
    try:
        spec = yaml.safe_load((root / "factory" / "factory.yaml").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return False
    return isinstance(spec, dict) and str(spec.get("name")) == m["home_name"]


def under(rel: str, places: list) -> bool:
    return any(rel == p or rel.startswith(p.rstrip("/") + "/") for p in places)


def found_in(line: str, m: dict, shipped: bool = True) -> list:
    """[(old spelling as written, what it is now, "name" or "word")] in one line: each refused match that no allowed use covers.
    Where `shipped` is false (a file the factory does not ship), only the old names are read."""
    out = []
    line = ESCAPE.sub("  ", line)  # an escape of a regular expression (a word boundary, a space) is no letter: the word after it is whole
    low = line.lower()
    named = []  # every match, with where it is
    for w in m["words"]:
        # an English use stands only as words: not as part of a name (after `.`, `_`, `/`, `-`, a quote or a bracket)
        allowed = None
        for kind in ("names", "refuse") if shipped else ("names",):
            for rx, anc, _ in w[kind]:
                if anc is not None and anc not in low:
                    continue
                for x in rx.finditer(line):
                    if allowed is None:
                        allowed = [(a.start(), a.end()) for al in w["allow"] for a in al.finditer(line)
                                   if " " not in al.pattern or a.start() == 0 or line[a.start() - 1] not in "._/-[$"]
                    if not any(s <= x.start() and x.end() <= e for s, e in allowed):
                        named.append((x.start(), x.end(), x.group(0), now_of(x.group(0), w), "name" if kind == "names" else "word"))
    for q in named:  # a word or a name inside a longer old name is told once, as the longer name
        if not any(r is not q and r[0] <= q[0] and q[1] <= r[1] and (r[1] - r[0] > q[1] - q[0] or r[4] == "name" != q[4]) for r in named):
            out.append(q[2:])
    return out


def now_of(old: str, w: dict) -> str:
    """What an old spelling is called now: the map's own rename of it, else the word of a one-word idea; empty when neither says."""
    o = old.lower().strip("`")
    for k in (o, o.replace("-", " ").replace("_", " "), o.replace(" ", "-"), o.rstrip("s")):
        if k in w["said"]:
            return w["said"][k]
    for k in sorted((k for k in w["said"] if k.endswith("-") and o.startswith(k)), key=len, reverse=True)[:1]:
        return w["said"][k] + old[len(k):]  # an identifier: its prefix renamed (an analysis's number stays)
    return w["word"] if not any(c in w["word"] for c in ",;") else ""


def problems(root: Path) -> list:
    """Every old name in the checked files, and every old word in the files the factory ships, one sentence each; empty when
    the vocabulary holds."""
    root = Path(root)
    if not (root / MAP).is_file():
        return [f"{MAP} is missing: it is the one map of the vocabulary this rule reads"]
    m = load(root)
    shipped = m["shipped"] + (m["home"] if is_home(root, m) else [])
    out = []
    for rel in files_of(root, m["checked"]):
        if rel == MAP:
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        ships = under(rel, shipped)
        key = (rel == HISTORY, ships, m["key"], text)
        if key not in SEEN:  # the same text is read once per process: the validator's self-test reads many copies of one tree
            SEEN[key] = found_in_text(text, m, rel == HISTORY, ships)
        for n, old, new, kind in SEEN[key]:
            if kind == "name" and new:
                out.append(f"{rel}:{n}: `{old}` is an old name of the factory's; since factory version 0.51.0 it is `{new}` ({MAP})")
            elif kind == "name":
                out.append(f"{rel}:{n}: `{old}` is an old name of the factory's, from before factory version 0.51.0 ({MAP})")
            else:
                out.append(f"{rel}:{n}: `{old}` is an old word, in a file the factory ships; "
                           + (f"the factory's word now is `{new}` ({MAP})" if new else f"{MAP} gives the factory's word now"))
    return out


SEEN = {}


def found_in_text(text: str, m: dict, history: bool, shipped: bool = True) -> list:
    """[(line number, old spelling, what it is now, kind)] in a file's text; in the change log, records before 0.51.0 are passed
    over. Only the lines that hold an anchor of the map's patterns are read with the patterns, and a line break is read across
    only where a pattern of more than one word has its anchor on one side of it."""
    out = []
    low = ESCAPE.sub("  ", text).lower()  # the case changes no line break, so a place in it has the line it has in the text
    kinds = ("names", "refuse") if shipped else ("names",)
    pats = [(anc, multi) for w in m["words"] for k in kinds for _, anc, multi in w[k]]
    if any(anc is None for anc, _ in pats):
        return out_whole(text, m, history, shipped)
    breaks = [x.start() for x in NEWLINE.finditer(low)]
    lines_at, multi_at = set(), set()
    for anc in {a for a, _ in pats}:
        multi = any(mu for a, mu in pats if a == anc)
        i = low.find(anc)
        while i >= 0:
            n = bisect.bisect_left(breaks, i) + 1
            lines_at.add(n)
            if multi:
                multi_at.add(n)
            i = low.find(anc, i + len(anc))
    if not lines_at:  # most files hold no anchor at all
        return out
    lines, skip = text.splitlines(), set()
    if history:
        for n, line in enumerate(lines, 1):
            try:
                if version_of(json.loads(line)) < FIRST:
                    skip.add(n)
            except (ValueError, AttributeError):
                pass
    for n in sorted(lines_at):
        if n not in skip and n <= len(lines):
            out += [(n, old, new, kind) for old, new, kind in found_in(lines[n - 1], m, shipped)]
    for n in sorted(multi_at | {k - 1 for k in multi_at}):  # a phrase wrapped onto the next line, in prose, a comment or a string carried on
        if n < 1 or n in skip or n + 1 in skip or n >= len(lines):
            continue
        a, b = lines[n - 1].rstrip().rstrip('"').rstrip(), CARRIED.sub("", lines[n])
        whole = {(o, w) for o, w, _ in found_in(a, m, shipped) + found_in(b, m, shipped)}
        out += [(n, old, new, kind) for old, new, kind in found_in(a + " " + b, m, shipped)
                if (old, new) not in whole and " " in old.strip()]
    return sorted(set(out), key=lambda q: (q[0], q[1]))


def out_whole(text: str, m: dict, history: bool, shipped: bool) -> list:
    """The same, every line read: for a map with a pattern that has no anchor."""
    lines, out = text.splitlines(), []
    for n, line in enumerate(lines, 1):
        if history:
            try:
                if version_of(json.loads(line)) < FIRST:
                    continue
            except (ValueError, AttributeError):
                pass
        out += [(n, old, new, kind) for old, new, kind in found_in(line, m, shipped)]
    return out


NEWLINE = re.compile("\n")
ESCAPE = re.compile(r"\\[bBdDsSwWnt]")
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
