#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""allow: the decision a role's tool call gets under the Claude Code harness.

Claude Code calls this before every tool call a role makes (a PreToolUse
hook in the rendered `.claude/agents/<role>.md`). It reads the role file in
`factory/agents/` each time, so the neutral file is the rule and nothing is
copied into a setting. It runs no language model. It allows what the role
file allows and blocks everything else, with the reason.

  Bash     one plain command and nothing else, of one shape:
           `uv run [--script] tools/<tool>.py <command>` and then that
           command's own options, where `tools/<tool>.py <command>` is in
           the role's `may_call`. The check does not try to read a command
           as a shell would. It refuses outright any command that holds
           ` $ \\ ; & | < > ( ) { } # ! or a line break, quoted or not, and
           anything outside quotes but letters, digits and _ @ + : , . / =
           -, so there is nothing left for a shell to read another way.
           Each option must be one the tool's own argument parser has,
           spelled out in full (`--b` is not `--by`; the tools take no
           shortened option either). A `--by` must be the role's own name:
           agent:<role> or agent:<role>-<anything>. A file or folder given
           to a command is checked as a read would be.
  Run      the same rule for a command already in words, run with no
           shell (the by-hand harness): nothing is quoted, so a bracket in
           a value is only a bracket.
  Write,   only a path that matches one of the role's `writes` patterns,
  Edit     and never a file the tools keep: a log, the record of what has
           been opened, a receipt, a recorded verdict, a recorded lead, a
           role, a skill, a tool, or the rendered files.
  Read,    anything except a path that an exploration beside it set aside
  Grep,    or that a study's plan beside it holds out, and a path the role
  Glob     file names under `must_never_see` as `path:<pattern>` (the review
           role's file names the analysis role's own account that way,
           in a folder of its own, record/analysis/, and as flat files,
           record/*analysis*). A search over a folder that holds such a
           path, however far down, is blocked too, and so is a search with
           no folder named or over a folder too large to walk: search a
           narrower place.
  wiki     the two read-only wiki tools, openwiki_search and openwiki_read,
           from any server; no other tool of any server.
  Skill    only a skill in the role's `may_call`.
  Agent    only a role in the role's `may_call` (the coordinating role).
  other    blocked.

What this does not do. It decides one tool call at a time from the call's
own text. It cannot see what a script run through `explore.py look` or
`sf.py test` does once it is running; the tools' own fence and the log
stand there. Claude Code hands a Bash command to a shell, and this check
cannot change that: what it can do is take only commands a shell reads one
way. And it only runs when the role is started through the rendered agent
file: a conversation started without it is not held by it.

Usage: allow.py --role ROLE     (the tool call as JSON on standard input;
                                 exit 0 allows, exit 2 blocks with the reason)
       allow.py --selftest
"""
import sys

sys.dont_write_bytecode = True
if __name__ == "__main__" and not (sys.flags.isolated and sys.flags.no_site and "sf-no-bytecode" in str(sys.pycache_prefix)):
    # A clean start. This tool runs itself again in a Python that reads no PYTHON variable, no user site, no start-up
    # file (.pth, sitecustomize) and not the folder this file is in, so that none of those can change what it does.
    # What a hostile environment ran before this line has already run: a stated limit (docs/WHAT-IS-ENFORCED.md).
    import os
    _again = [sys.executable, "-I", "-S", "-B", "-X", "pycache_prefix=" + ("/dev/null/sf-no-bytecode" if os.name == "posix" else os.path.join(os.environ.get("TEMP", "."), f"sf-no-bytecode-{os.getpid()}")), os.path.abspath(__file__), *sys.argv[1:]]
    # uv's own configuration (A6-09). `uv run` reads a uv.toml, a pyproject.toml's [tool.uv] and a .python-version from the folder
    # it runs in and every folder above, and they choose this tool's interpreter and where its packages come from, before any
    # line here runs. When uv started this process without `--no-config` and such a file is at or above the repository or the
    # working folder, the tool refuses, saying so, before it imports a package. Read from /proc on Linux; elsewhere, uv's mark.
    def _uv_config_refusal():
        import re as _re
        try:
            _pp = os.getppid()
            _words = open(f"/proc/{_pp}/cmdline", "rb").read().decode(errors="replace").split("\0")
            _by_uv = os.path.basename(os.readlink(f"/proc/{_pp}/exe")) == "uv" or os.path.basename(_words[0]) == "uv"
        except OSError:
            _words, _by_uv = [], bool(os.environ.get("UV"))
        if not _by_uv or "--no-config" in _words or os.environ.get("UV_NO_CONFIG", "").lower() in ("1", "true", "yes", "on"):
            return None
        found = []
        for _top in dict.fromkeys([os.getcwd(), os.path.dirname(os.path.abspath(__file__))]):
            _d = os.path.abspath(_top)
            while True:
                for _n in ("uv.toml", "pyproject.toml", ".python-version"):
                    _f = os.path.join(_d, _n)
                    if os.path.isfile(_f):
                        try:
                            _t = open(_f, encoding="utf-8", errors="replace").read(200000)
                        except OSError:
                            _t = "unreadable"
                        if (_n == "uv.toml" or (_n == "pyproject.toml" and _re.search(r"(?m)^\s*\[+\s*tool\.uv", _t))
                                or (_n == ".python-version" and not _re.fullmatch(r"\s*((cpython-)?3(\.\d+){0,2}\s*)+", _t))):
                            found.append(_f)
                if os.path.dirname(_d) == _d:
                    break
                _d = os.path.dirname(_d)
        return sorted(set(found)) or None
    _cfg = _uv_config_refusal()
    if _cfg:
        sys.stderr.write("REFUSED: A UV CONFIGURATION AT OR ABOVE THE REPOSITORY OR THE WORKING FOLDER (" + ", ".join(_cfg) + ") CHOSE WHERE "
                         "THIS TOOL'S OWN PACKAGES AND INTERPRETER CAME FROM, AND UV READ IT. NOTHING WAS RUN. Start the tool with "
                         "`uv run --no-config " + sys.argv[0] + " ...` (or UV_NO_CONFIG=1), or remove that file.\n")
        sys.exit(2)
    if os.name == "posix":
        os.execv(sys.executable, _again)
    import subprocess
    sys.exit(subprocess.call(_again))
if __name__ == "__main__":
    # The packages this tool declares, from the environment its interpreter belongs to, put on the import path by
    # hand and last: nothing in that folder is run at start-up.
    import os
    import sysconfig
    _env = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))
    _lib = ([os.path.join(_env, "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages"),
             os.path.join(_env, "Lib", "site-packages")] if os.path.isfile(os.path.join(_env, "pyvenv.cfg"))
            else [sysconfig.get_paths()["purelib"], sysconfig.get_paths()["platlib"]])
    sys.path += [p for p in dict.fromkeys(_lib) if os.path.isdir(p) and p not in sys.path]

import argparse  # noqa: E402
import fnmatch  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402


class _SourceOnly(importlib.machinery.SourceFileLoader):
    """A module of this factory is loaded from its source text, compiled here, and never from cached bytecode beside it."""

    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


def _source_spec(name, path):
    return importlib.util.spec_from_file_location(name, path, loader=_SourceOnly(name, str(path)))


ROOT = Path(__file__).resolve().parent.parent.parent.parent  # the repository: this file is in factory/harnesses/<harness>/
KEPT_BY_THE_TOOLS = ("*-log.jsonl", "openings.jsonl", "set-aside.json", "lead.json", "lead.md", "curation-list.json", "scorecard.json",
                     "queue.json", "hand-over.json", "judgements.jsonl")
KEPT_FOLDERS = ("receipts", "verdicts", "leads", "hand-over", "notes", "lock-request", "signature-request", ".claude", "agents", "skills",
                "harnesses", "runners", "scorers", "benchmarks", "automations", "tools", "factory", "compute", ".git", ".github")
KEPT_AT_THE_TOP = ("methods",)  # the factory's own methods/ at the top of the repository; a study's own methods/ folder is the analysis role's
WIKIS = ("openwiki", "wiki")    # no role writes below a wiki, whatever a pattern would match further down
TOO_LONG = 4000                 # characters: a command longer than this is refused unread, so the check never runs past its time
READ_TOOLS = ("Read", "Grep", "Glob", "NotebookRead")
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
WIKI_TOOLS = ("openwiki_search", "openwiki_read")  # read-only, from any server
HARMLESS = ("TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet")


def role_file(role: str, root: Path = ROOT) -> dict:
    path = root / "factory" / "agents" / role / "agent.md"
    if not re.fullmatch(r"[a-z][a-z-]*", role or "") or not path.is_file():
        raise ValueError(f"there is no role file factory/agents/{role}/agent.md")
    text = path.read_text(encoding="utf-8")
    end = text.find("\n---\n", 4)
    fm = yaml.safe_load(text[4:end]) if text.startswith("---\n") and end > 0 else None
    if not isinstance(fm, dict):
        raise ValueError(f"factory/agents/{role}/agent.md has no front matter that parses")
    return fm


NEVER = set("`$\\;&|<>(){}#!")  # what a shell acts on, or reads as the start of a comment: refused anywhere, quoted or not
PLAIN = re.compile(r"[A-Za-z0-9_@+:,./=-]")  # what a word may hold outside quotes
SHAPE = ("a role runs one plain command and nothing else: `uv run tools/<tool>.py <command> ...` with each option spelled out. "
         "Write values in plain words. Outside quotes a word holds letters, digits and _ @ + : , . / = -; inside single or double "
         "quotes it may also hold spaces and ? * [ ] ~ % ^. Nowhere, quoted or not: ` $ \\ ; & | < > ( ) { } # ! or a line break")


def plain_words(command: str) -> tuple:
    """(the words of a command, None) or (None, why it is refused). This does not try to read a command the way a
    shell does. It takes only commands so plain that every shell reads them one way: words of harmless characters,
    whole quoted stretches with nothing a shell acts on inside them, single spaces between. Anything else is
    refused outright, so there is no second reading for a command to hide in."""
    for ch in command:
        if ch in NEVER or ord(ch) < 32 or ord(ch) == 127:
            shown = {"\n": "a line break", "\r": "a line break", "\t": "a tab"}.get(ch, f"`{ch}`" if ch in NEVER else "a control character")
            return None, f"the command holds {shown}. {SHAPE}"
    words, cur, i = [], None, 0
    while i < len(command):
        ch = command[i]
        if ch == " ":
            if cur is not None:
                words.append(cur)
                cur = None
        elif ch in "'\"":
            end = command.find(ch, i + 1)
            if end < 0:
                return None, "a quote in the command is not closed"
            cur = (cur or "") + command[i + 1:end]
            i = end
        elif PLAIN.fullmatch(ch):
            if cur is None and ch == "=":
                return None, f"a word of the command begins with `=` outside quotes, which one shell expands. {SHAPE}"
            cur = (cur or "") + ch
        else:
            return None, f"the command holds `{ch}` outside quotes. {SHAPE}"
        i += 1
    if cur is not None:
        words.append(cur)
    return words, None


_TOOLS = {}


def options_of(tool: Path, command: str) -> tuple | None:
    """(each option of one command of a tool and whether it takes a value, how many plain words it takes, whether it
    takes a command after `--`), read from the tool's own argument parser, so this check and the tool cannot read an
    option differently. None when the tool has no such command or its parser cannot be read."""
    if tool not in _TOOLS:
        try:
            spec = _source_spec("allowed_" + tool.stem, tool)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            parser = mod.build_parser()
            _TOOLS[tool] = next(a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        except Exception:  # a tool that cannot be read allows nothing
            _TOOLS[tool] = None
    commands = _TOOLS[tool]
    if not commands or command not in commands:
        return None
    options, plain, remainder = {}, 0, False
    for act in commands[command]._actions:
        if act.option_strings:
            options.update({o: act.nargs != 0 for o in act.option_strings})
        elif act.nargs == argparse.REMAINDER:
            remainder = True
        else:
            plain += 1
    return options, plain, remainder


def declared_model(fm: dict, root: Path = ROOT) -> str | None:
    """The model a role's file declares, or the definition's default when the file names none."""
    if fm.get("model"):
        return str(fm["model"])
    try:
        return str((yaml.safe_load((root / "factory" / "factory.yaml").read_text(encoding="utf-8")).get("agentDefaults") or {}).get("model") or "") or None
    except (OSError, yaml.YAMLError, AttributeError):
        return None


def argv_problem(words: list, role: str, fm: dict, cwd: Path, root: Path = ROOT) -> str | None:
    """Why a command, already in words, is not one this role may run. One shape is taken: `uv run [--no-config] [--script]
    tools/<tool>.py <command>`, then that command's own options, each spelled out in full, and its plain words."""
    if words[:2] != ["uv", "run"]:
        return "a role's command starts with `uv run tools/<tool>.py <command>`"
    i = 2
    while i < len(words) and words[i] in ("--script", "--no-config") and words[i] not in words[2:i]:
        i += 1  # uv's own two options here: a script, and no configuration of the folder or above read (A6-09)
    if i + 1 >= len(words):
        return "a role's command is `uv run tools/<tool>.py <command> ...`"
    script = (cwd / words[i]).resolve()
    if script.parent != (root / "tools").resolve() or not script.is_file():
        return f"`{words[i]}` is not a tool of this package (under tools/ in {root})"
    call = f"{script.relative_to(root.resolve()).as_posix()} {words[i + 1]}"
    allowed = [str(c) for c in fm.get("may_call") or [] if not str(c).startswith(("skill:", "role:"))]
    if call not in allowed:
        return f"the {role} agent may not call `{call}`. Its role file allows: {', '.join(allowed)}"
    known = options_of(script, words[i + 1])
    if known is None:
        return f"the options of `{call}` could not be read from the tool, so the command is not allowed"
    options, plain, remainder = known
    rest = words[i + 2:]
    if "--" in rest:
        if not remainder:
            return f"`{call}` takes no command after `--`"
        rest = rest[:rest.index("--")]  # the words of a look belong to the look; explore.py reads them
    values, j, seen = [], 0, 0
    while j < len(rest):
        w = rest[j]
        if w.startswith("-") and w != "-":
            name, eq, value = w.partition("=")
            if name not in options:
                return (f"`{name}` is not an option of `{call}`. Each option is spelled out in full ({', '.join(sorted(o for o in options if o.startswith('--')))}); "
                        "a shortened option is not taken")
            if options[name]:
                if not eq:
                    j += 1
                    if j >= len(rest) or rest[j].startswith("-"):
                        return f"`{name}` is followed by its value, and a value does not begin with a dash"
                    value = rest[j]
                values.append((name, value))
            elif eq:
                return f"`{name}` takes no value"
            elif name == "--use-workspace-code":
                return ("`--use-workspace-code` runs code a workspace carries in place of the factory's own: whether to trust that code is a "
                        "person's decision and a person's command, never a role's")
        else:
            seen += 1
            if seen > plain:
                return f"`{w}` is a word `{call}` has no place for: every value follows its option"
            values.append((None, w))
        j += 1
    declared = declared_model(fm, root)
    for name, value in values:
        if name == "--people-not-verified":
            return ("`--people-not-verified` opens held-out data on a lock nobody has verified with the platform: whether a place has no "
                    "network, and whether to spend the held-out data there, is a person's decision and a person's command, never a role's")
        if str(value).casefold().startswith(("human:", "platform:")):
            return (f"{name or 'the word'} `{value}` names a person or a platform: a role types its own name and other roles' names, "
                    "never a person's. Who asked, who reviews as a person and who approved are recorded by people, where they act")
        if name == "--model" and declared and value != declared:
            return (f"`--model {value}` is not the model this role's file declares ({declared}): an agent says which model it is, "
                    "and under this harness that is the one its file asks for")
        if name == "--by" and not (value == f"agent:{role}" or value.startswith(f"agent:{role}-")):
            return f"`--by {value}` is not this role's name: the {role} agent acts as agent:{role} or agent:{role}-<suffix>"
        if value and (cwd / value).exists():  # a tool reads the files it is given: what the role may not read, it may not hand to a tool
            why = read_problem(value, fm, cwd, search=(cwd / value).is_dir())
            if why:
                return f"{name or 'the word'} `{value}`: {why}"
    return None


def bash_problem(command: str, role: str, fm: dict, cwd: Path, root: Path = ROOT) -> str | None:
    if len(command) > TOO_LONG:
        return f"the command is {len(command)} characters long; a role's command is one short line (at most {TOO_LONG} characters)"
    words, why = plain_words(command)
    return why if words is None else argv_problem(words, role, fm, cwd, root)


def places_roles_write(root: Path) -> set:
    """Every folder name any role's `writes` pattern spells out, and the wikis. A pattern is read from the top of the
    work: no folder above the part of a path it matches may be one of these, so `studies/*/finding-draft/*` is not a
    way into `openwiki/studies/s/finding-draft/`, nor `explorations/*/looks/*.py` into another role's `review/` folder."""
    out = set(WIKIS)
    for f in (Path(root) / "factory" / "agents").glob("*/agent.md"):
        try:
            fm = yaml.safe_load(f.read_text().split("---", 2)[1]) or {}
        except (OSError, IndexError, yaml.YAMLError):
            continue
        for pat in fm.get("writes") or []:
            out |= {piece for piece in str(pat).split("/")[:-1] if not set(piece) & set("*?[")}
    return out


def matches_from_the_top(p: Path, pat: str, places: set) -> bool:
    """Does a path match a `writes` pattern, piece by piece, with `*` never crossing a folder, and with nothing above
    the match that is itself a place a role writes or a wiki?"""
    parts, pieces = list(p.parts), [q for q in str(pat).split("/") if q]
    if len(parts) < len(pieces):
        return False
    tail, above = parts[len(parts) - len(pieces):], parts[:len(parts) - len(pieces)]
    return all(fnmatch.fnmatchcase(tail[k], pieces[k]) for k in range(len(pieces))) and not set(above) & places


def study_tool(root: Path = ROOT):
    """The study tool, loaded by its path, for the one reading of what a plan holds out."""
    if "sf" not in sys.modules:
        spec = _source_spec("sf", Path(root) / "tools" / "sf.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["sf"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["sf"]


def text_after(call: dict, p: Path) -> str | None:
    """What a file would hold after a write call, or None when that cannot be worked out."""
    given = call.get("tool_input") or {}
    if "content" in given:
        return str(given["content"])
    try:
        text = p.read_text()
    except OSError:
        return None
    edits = given.get("edits") if isinstance(given.get("edits"), list) else [given]
    for e in edits:
        old, new = e.get("old_string"), e.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str) or old not in text:
            return None
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def held_out_problem(p: Path, call: dict, root: Path) -> str | None:
    """Why a write to an analysis plan is blocked: the study's held-out block is on record, and the write would change it.
    What is held out is the one part of a plan no role rewrites; the coordinating step records a change with its
    reason (`sf.py held-out-change`) after a person has made it."""
    if p.name != "analysis-plan.yaml":
        return None
    record = p.parent.parent / "held-out.jsonl"
    last = None
    try:
        for ln in record.read_text().splitlines():
            e = json.loads(ln)
            if isinstance(e, dict) and e.get("dir") == p.parent.name:
                last = e
    except (OSError, ValueError):
        return None
    if last is None:
        return None
    text = text_after(call, p)
    try:
        plan = yaml.safe_load(text) if text is not None else None
        same = isinstance(plan, dict) and study_tool(root).held_out_block(plan)["sha"] == last["sha"]
    except (yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError):
        same = False
    if same:
        return None
    return (f"`{p.name}`: this study's held-out block is on record (beside the studies, in held-out.jsonl), and this write would change it "
            "or leave a plan that cannot be read. What is held out is not rewritten by a role: a person edits it, and the "
            "coordinating step records the change with its reason (`sf.py held-out-change`), which the lock then shows")


def write_problem(path: str, role: str, fm: dict, cwd: Path, call: dict | None = None, root: Path = ROOT) -> str | None:
    p = Path(os.path.normpath(cwd / path))
    try:
        from_top = p.relative_to(Path(os.path.normpath(root))).parts
    except ValueError:
        from_top = ()
    if (any(fnmatch.fnmatch(p.name, pat) for pat in KEPT_BY_THE_TOOLS) or any(part in KEPT_FOLDERS for part in p.parts[:-1])
            or (from_top and from_top[0] in KEPT_AT_THE_TOP)):
        return f"`{path}` is kept by the tools or is part of the factory's own files; no role writes it by hand"
    places = places_roles_write(root)
    for pat in fm.get("writes") or []:
        if matches_from_the_top(p, str(pat), places):
            return held_out_problem(p, call or {}, root)
    return (f"the {role} agent may not write `{path}`. Its role file lets it write: "
            + (", ".join(str(w) for w in fm.get("writes") or []) or "nothing")
            + " (each read from the top of the work, a `*` standing for one name and never for a run of folders)")


def declared_in(folder: Path) -> list:
    """What the explorations and studies directly below a folder say is set aside or held out, as paths: each
    exploration's set-aside paths, each plan's held-out paths as the plan has them now, and every held-out path a
    study ever declared (the record beside the studies keeps them from the first time a tool saw the plan, so an
    edit of the plan takes nothing off the list)."""
    out = []
    for f in folder.glob("explorations/*/set-aside.json"):
        try:
            out += [Path(q) for q in json.loads(f.read_text())["set_aside"].get("paths") or []]
        except (OSError, ValueError, KeyError, AttributeError):
            pass
    for f in folder.glob("studies/*/analysis-plan.yaml"):
        try:
            plan = yaml.safe_load(f.read_text())
            rels = [plan["data"]["held_out"].get("path")] + [(t or {}).get("data") for t in (plan.get("tests") or {}).values()]
            out += [f.parent / r for r in rels if isinstance(r, str) and r]
        except (OSError, yaml.YAMLError, KeyError, TypeError, AttributeError):
            pass
    try:
        for ln in (folder / "studies" / "held-out.jsonl").read_text().splitlines():
            out += [Path(q) for q in json.loads(ln).get("paths") or []]
    except (OSError, ValueError, AttributeError):
        pass
    return out


def fenced_paths(p: Path, workspace: Path | None = None) -> list:
    """What is set aside or held out, as paths: declared by the explorations and studies above the path being
    read, and by every exploration and study anywhere in the workspace the role works in. A path an exploration
    declared is fenced wherever on the disk it lies."""
    out = []
    for up in list(p.parents)[:8]:
        out += declared_in(up)
    if workspace is not None and workspace.is_dir():
        walked = 0
        for base, dirs, _files in os.walk(workspace):
            dirs[:] = sorted(d for d in dirs if d not in (".git", "node_modules", ".venv", "__pycache__"))
            walked += len(dirs)
            if walked > TOO_BROAD or len(Path(base).relative_to(workspace).parts) > 6:
                dirs[:] = []
                continue
            if "explorations" in dirs or "studies" in dirs:
                out += declared_in(Path(base))
    return out


def never_seen_patterns(fm: dict) -> list:
    """The `path:<pattern>` entries of a role's `must_never_see`: places the role has no business reading, as patterns.
    An entry `path:!<pattern>` is an exception to the others: the role's own place inside a folder it otherwise never sees."""
    return [str(x)[5:].strip() for x in fm.get("must_never_see") or [] if str(x).startswith("path:") and str(x)[5:].strip()
            and not str(x)[5:].strip().startswith("!")]


def own_places(fm: dict) -> list:
    return [str(x)[6:].strip() for x in fm.get("must_never_see") or [] if str(x).startswith("path:!") and str(x)[6:].strip()]


def never_sees(posix: str, fm: dict) -> str | None:
    """The pattern that says a role must never see a path, or None: a never-see pattern names it and no exception does."""
    if any(names_place(posix, mine) for mine in own_places(fm)):
        return None
    return next((pat for pat in never_seen_patterns(fm) if names_place(posix, pat)), None)


def same_file_in_a_place_never_seen(p: Path, fm: dict, workspace: Path) -> str | None:
    """A hard link: the file a role asks for is, on the disk, a file in a place it must never see, under another
    name. Read by what the file is (its device and number), over the workspace, as far as TOO_BROAD entries."""
    try:
        st = os.stat(p)
    except OSError:
        return None
    if st.st_nlink < 2 or not workspace.is_dir():
        return None
    walked = 0
    for base, dirs, files in os.walk(workspace):
        walked += len(dirs) + len(files)
        if walked > TOO_BROAD:
            return None
        for name in files:
            q = Path(base) / name
            try:
                other = os.stat(q)
            except OSError:
                continue
            if (other.st_dev, other.st_ino) == (st.st_dev, st.st_ino) and never_sees(q.as_posix(), fm):
                return q.as_posix()
    return None


def names_place(posix: str, pat: str) -> bool:
    """Does a path lie at, or below, a place a pattern names? The pattern is matched piece by piece against every run
    of folders in the path, in any case, so `record/*analysis*` names `x/record/02-analysis.answer.md`, the folder
    `x/record/analysis` and every file below it, and does not name `x/record/review/on-the-analysis.md`."""
    parts = [q for q in posix.casefold().split("/") if q]
    for want in {pat.casefold(), pat.casefold().removesuffix("/*")}:
        pieces = [q for q in want.split("/") if q]
        for start in range(0, len(parts) - len(pieces) + 1):
            if all(fnmatch.fnmatchcase(parts[start + k], pieces[k]) for k in range(len(pieces))):
                return True
    return False


TOO_BROAD = 50000  # files and folders: a search over more than this is not walked, and is refused as too broad


def read_problem(path: str | None, fm: dict, cwd: Path, search: bool = False, pattern: str | None = None) -> str | None:
    if not fm.get("must_never_see"):
        return None
    if not path and not search:
        return "the call names nothing to read"
    p = Path(os.path.normpath(cwd / (path or ".")))
    never = never_seen_patterns(fm)
    for shown, q in ((path, p), (path, Path(os.path.realpath(p)))):
        pat = never_sees(q.as_posix(), fm)
        if pat:
            return (f"`{shown}` is in a place this role must never see ({pat}; the role file's `must_never_see` says what "
                    "it is: the account of the agent whose work it checks, or the acceptance set of blind cases). "
                    "Work from the files of the work itself")
    if never and not search and p.is_file():
        twin = same_file_in_a_place_never_seen(p, fm, cwd)
        if twin:
            return (f"`{path}` is the same file as `{twin}`, under another name (a hard link), and that is a place this role must "
                    "never see. Work from the files of the work itself")
    if search and never:
        if pattern and (Path(pattern).is_absolute() or ".." in pattern or pattern.startswith("~")):
            return "a search pattern that leaves the folder it is given is not taken: name the folder in `path`"
        for top in dict.fromkeys([p, Path(os.path.realpath(p))]):  # the folder as it is named, and the folder a link leads to
            if not top.is_dir():
                continue
            walked = 0
            for base, dirs, files in os.walk(top, followlinks=False):  # every folder, the ones tools usually skip included
                walked += len(dirs) + len(files)
                if walked > TOO_BROAD:
                    return (f"a search over `{path or '.'}` is too broad to check for the places this role must never see; "
                            "search a narrower place, such as the exploration's own folder")
                for name in dirs + files:
                    q = Path(base) / name
                    pat = never_sees(q.as_posix(), fm) or (never_sees(os.path.realpath(q), fm) if q.is_symlink() else None)
                    if pat:
                        return (f"a search over `{path or '.'}` would read a place this role must never see ({pat}); search a "
                                "narrower place, such as the exploration's own folder")
    fenced = fenced_paths(p, cwd)
    if search and p.is_dir():  # what explorations and studies below the folder searched say is set aside or held out
        walked = 0
        for base, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
            walked += len(dirs) + len(files)
            if walked > TOO_BROAD:
                return f"a search over `{path or '.'}` is too broad to check for set-aside and held-out data; search a narrower place"
            if Path(base).name in ("explorations", "studies"):
                fenced += fenced_paths(Path(base) / "x")
    real = Path(os.path.realpath(p))
    for q in fenced:
        q = Path(os.path.normpath(q))
        if real == q or q in real.parents or real == Path(os.path.realpath(q)) or Path(os.path.realpath(q)) in real.parents:
            return f"`{path}` is set aside or held out; this role has no route to it"
        if p == q or q in p.parents:
            return f"`{path}` is set aside or held out; this role has no route to it"
        if search and p in q.parents and q.exists():
            return f"a search over `{path or '.'}` would read `{q}`, which is set aside or held out; search a narrower place"
    return None


def decide(role: str, call: dict, root: Path = ROOT) -> str | None:
    """None when the call is allowed, or the reason it is blocked."""
    try:
        fm = role_file(role, root)
    except (ValueError, OSError, yaml.YAMLError) as e:
        return f"{e}; with no role file nothing is allowed"
    tool, given = str(call.get("tool_name") or ""), call.get("tool_input") or {}
    cwd = Path(call.get("cwd") or os.getcwd())
    if tool == "Bash":
        return bash_problem(str(given.get("command") or ""), role, fm, cwd, root)
    if tool == "Run":  # a command already in words, run with no shell (the by-hand harness): the same rule, with nothing for a shell to read
        argv = given.get("argv")
        return argv_problem([str(w) for w in argv], role, fm, cwd, root) if isinstance(argv, list) and argv else "no command was given"
    if tool in WRITE_TOOLS:
        return write_problem(str(given.get("file_path") or given.get("notebook_path") or ""), role, fm, cwd, call, root)
    if tool in READ_TOOLS:
        return read_problem(given.get("file_path") or given.get("path"), fm, cwd, search=tool in ("Grep", "Glob"),
                            pattern=str(given.get("pattern") or "") if tool == "Glob" else None)
    if tool == "Skill":
        name = str(given.get("skill") or given.get("name") or "")
        return None if f"skill:{name}" in (fm.get("may_call") or []) else f"the {role} agent may not use the skill `{name}`"
    if tool in ("Agent", "Task"):
        name = str(given.get("subagent_type") or "")
        return None if f"role:{name}" in (fm.get("may_call") or []) else f"the {role} agent may not start `{name or 'an unnamed agent'}`"
    if tool in HARMLESS:
        return None
    if tool.startswith("mcp__"):
        return mcp_problem(tool, role, fm, root, given)
    return f"the {role} agent has no use for the tool `{tool}`; it is not in its role"


def declared_servers(root: Path = ROOT) -> dict:
    """The MCP servers factory.yaml declares (`mcp_servers`), read at the time of the call."""
    try:
        got = yaml.safe_load((root / "factory" / "factory.yaml").read_text(encoding="utf-8")).get("mcp_servers")
    except (OSError, yaml.YAMLError, AttributeError):
        got = None
    return got if isinstance(got, dict) else {}


def runs_tool(sv: dict, tool: str) -> bool:
    """Does a declared server's command run this package's tools/<tool>, whatever the server is called?"""
    words = sv.get("command") if isinstance(sv.get("command"), list) else []
    return any(str(w).replace("\\", "/").rstrip("/").endswith(f"tools/{tool}") for w in words)


def extensions_tool(root: Path = ROOT):
    """tools/extensions.py, loaded by its path: which knowledge bases the definition declares, and where they are."""
    if "extensions" not in sys.modules:
        spec = _source_spec("extensions", ROOT / "tools" / "extensions.py")  # this package's own, never a workspace's
        mod = importlib.util.module_from_spec(spec)
        sys.modules["extensions"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["extensions"]


def wiki_call_problem(name: str, given: dict, role: str, fm: dict, root: Path) -> str | None:
    """A6-03: what the wiki server returns is read by the role, so the role's `must_never_see`, and the set-aside and held-out
    paths, apply to it as to a direct read. A read is checked as a Read of the page it names; a search reads every page of
    every base it searches, so it is refused for a role when any base holds a place that role must never see."""
    try:
        bases = extensions_tool(root).knowledge_bases(Path(root) / "factory")
    except Exception as e:  # noqa: BLE001  nothing is allowed through a reading that failed
        return f"the knowledge bases the definition declares could not be read ({type(e).__name__}), so no wiki call is allowed"
    roots = [Path(b["path"]) for b in bases if not b.get("absent")]
    if name == "openwiki_read":
        want = str(given.get("base") or "")
        pick = next((Path(b["path"]) for b in bases if b["name"] == want), None) if want else (roots[0] if roots else None)
        if pick is None:
            return f"no knowledge base named `{want}` is declared" if want else "the definition declares no knowledge base"
        page = Path(os.path.normpath(pick / str(given.get("path") or "")))
        if not page.is_relative_to(pick):
            return f"`{given.get('path')}` is not a page of the base `{want or pick.name}`"
        why = read_problem(str(page), fm, Path(root))
        return f"through the wiki server: {why}" if why else None
    for base in roots:
        why = read_problem(str(base), fm, Path(root), search=True)
        if why:
            return f"a wiki search would read the base `{base.name}`, and for the {role} agent: {why}"
    return None


def mcp_problem(tool: str, role: str, fm: dict, root: Path = ROOT, given: dict | None = None) -> str | None:
    """A tool of an MCP server (`mcp__<server>__<tool>`) is allowed only from a server the agent's file names, declared in
    factory.yaml, and, where the declaration lists its tools, only one of those. A server whose command runs the factory
    server is for people whatever its name (A6-16). A call to the wiki server meets the role's `must_never_see` (A6-03).
    What an outside server then does is its own."""
    parts = tool.split("__", 2)
    server, name = (parts[1], parts[2]) if len(parts) == 3 else (parts[1] if len(parts) > 1 else "", "")
    named = [str(n) for n in fm.get("mcp_servers") or []]
    if server not in named:
        return (f"the {role} agent may not call the MCP server `{server}`: its file names " + (", ".join(f"`{n}`" for n in named) or "none")
                + " under `mcp_servers`")
    sv = declared_servers(root).get(server)
    if not isinstance(sv, dict) or sv.get("for_people") is True:
        return f"the MCP server `{server}` is not one factory.yaml declares for an agent"
    if runs_tool(sv, "factory_server.py"):
        return f"the MCP server `{server}` runs the factory server (tools/factory_server.py), which is for people whatever it is called"
    listed = [str(t) for t in sv.get("tools") or []]
    if listed and name not in listed:
        return f"the MCP server `{server}` offers the {role} agent only {', '.join(listed)}; `{name or tool}` is not one of them"
    if runs_tool(sv, "wiki_server.py"):
        return wiki_call_problem(name, given or {}, role, fm, root)
    return None


def selftest() -> int:
    results = []
    cwd = str(ROOT)

    def blocked(role: str, tool: str, **given) -> bool:
        return decide(role, {"tool_name": tool, "tool_input": given, "cwd": cwd}) is not None

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    x = "examples/w/explorations/E1"
    ok("analysis may run a look", not blocked("analysis", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:analysis --why 'see pairs' -- uv run looks/a.py d.json"))
    ok("analysis may start an exploration", not blocked("analysis", "Bash", command=f"uv run tools/explore.py start --exploration {x} --by agent:analysis-1 --id E1"))
    ok("analysis may not record a review", blocked("analysis", "Bash", command=f"uv run tools/explore.py review --exploration {x} --by agent:analysis --verdict no-holes-found --file r.md"))
    ok("analysis may not act under the review role's name", blocked("analysis", "Bash", command=f"uv run tools/explore.py note --exploration {x} --by agent:review --kind missing --about a --text b"))
    ok("a role may name the model its file declares and no other: another role's model, a made-up one and `auto` are blocked",
       not blocked("analysis", "Bash", command=f"uv run tools/explore.py note --exploration {x} --by agent:analysis --model claude-sonnet-5-5 --kind missing --about a --text b")
       and blocked("analysis", "Bash", command=f"uv run tools/explore.py note --exploration {x} --by agent:analysis --model claude-opus-5-5 --kind missing --about a --text b")
       and blocked("analysis", "Bash", command=f"uv run tools/explore.py note --exploration {x} --by agent:analysis --model auto --kind missing --about a --text b")
       and blocked("review", "Bash", command=f"uv run tools/sf.py note --study {x} --by agent:review --model=claude-sonnet-5-5 --kind missing --about a --text b")
       and not blocked("review", "Bash", command=f"uv run tools/sf.py note --study {x} --by agent:review --model=claude-opus-5-5 --kind missing --about a --text b"))
    ok("analysis may not act under a person's name", blocked("analysis", "Bash", command=f"uv run tools/explore.py note --exploration {x} --by human:someone --kind missing --about a --text b"))
    ok("analysis may not make the hand-over", blocked("analysis", "Bash", command=f"uv run tools/explore.py hand-over --exploration {x} --by agent:analysis --study-id S"))
    ok("no role may lock", all(blocked(r, "Bash", command=f"uv run tools/sf.py lock --study s --by agent:{r} --evidence https://e.org/1") for r in ("coordinating", "analysis", "review", "curating")))
    ok("no role may sign", all(blocked(r, "Bash", command=f"uv run tools/sf.py signature --study s --by agent:{r} --decision signed") for r in ("coordinating", "analysis", "review", "curating")))
    ok("no role may record a person's so what on a lead, typed or as the platform",
       all(blocked(r, "Bash", command=f"uv run tools/explore.py so-what --exploration {x} --by {who} --answer worth-confirming {how}")
           for r in ("coordinating", "analysis", "review", "curating")
           for who, how in ((f"agent:{r}", "--local-practice"), ("human:throwaway-placeholder", "--local-practice"), ("platform:github", "--record-comment c.json"))))
    ok("the coordinating role may draft the question a person is asked about a reviewed lead",
       not blocked("coordinating", "Bash", command=f"uv run tools/explore.py ask-so-what --exploration {x} --by agent:coordinating --model claude-sonnet-5-5 --file q.yaml --read-lead {'a' * 64}"))
    ok("review may record a review", not blocked("review", "Bash", command=f"uv run tools/explore.py review --exploration {x} --by agent:review --verdict holes-found --file r.md"))
    ok("review may recheck a look", not blocked("review", "Bash", command=f"uv run tools/explore.py recheck --exploration {x} --look LOOK-001"))
    ok("review may not run a look", blocked("review", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:review --why w -- uv run looks/a.py"))
    ok("curating may check drafts", not blocked("curating", "Bash", command="uv run tools/knowledge.py check-drafts --queue q --bundle b"))
    ok("curating may not run a look", blocked("curating", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:curating --why w -- uv run looks/a.py"))
    ok("coordinating may make the hand-over", not blocked("coordinating", "Bash", command=f"uv run tools/explore.py hand-over --exploration {x} --by agent:coordinating --study-id S"))
    ok("coordinating may not run a look", blocked("coordinating", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:coordinating --why w -- uv run looks/a.py"))
    ok("a quoted reason in plain words is taken, a question mark and a comma included",
       not blocked("analysis", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:analysis --why 'do the pairs within 15 min, all of them, give one gain?' -- uv run looks/a.py"))
    ok("brackets and a semicolon are refused even inside quotes: nothing a shell acts on is taken anywhere",
       blocked("analysis", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:analysis --why 'pairs (within 15 min); then gain' -- uv run looks/a.py"))
    ok("a subshell is blocked", blocked("analysis", "Bash", command=f"(uv run tools/explore.py status --exploration {x})"))
    ok("a command after a semicolon is blocked", blocked("analysis", "Bash", command=f"uv run tools/explore.py status --exploration {x}; cat secret"))
    ok("a variable inside double quotes is blocked", blocked("analysis", "Bash", command='uv run tools/explore.py status --exploration "$HOME"'))
    ok("a chained command is blocked", blocked("analysis", "Bash", command=f"uv run tools/explore.py status --exploration {x} && cat secret"))
    ok("a piped command is blocked", blocked("analysis", "Bash", command=f"uv run tools/explore.py status --exploration {x} | tee out"))
    ok("a substitution is blocked", blocked("analysis", "Bash", command="uv run tools/explore.py status --exploration $(cat x)"))
    ok("a redirection is blocked", blocked("analysis", "Bash", command=f"uv run tools/explore.py status --exploration {x} > lead.md"))
    ok("a bare interpreter is blocked", blocked("analysis", "Bash", command="python3 looks/a.py held-out.json"))
    ok("a fetch is blocked", blocked("analysis", "Bash", command="curl https://example.org/data"))
    ok("a tool of the same name somewhere else is blocked", blocked("analysis", "Bash", command="uv run /tmp/tools/explore.py status --exploration x"))
    ok("an environment assignment in front is blocked", blocked("analysis", "Bash", command=f"X=1 uv run tools/explore.py status --exploration {x}"))
    ok("analysis may write a look script", not blocked("analysis", "Write", file_path=f"{x}/looks/pairs.py"))
    ok("analysis may write the lead file", not blocked("analysis", "Write", file_path=f"{x}/lead.yaml"))
    ok("analysis may not write the recorded lead", blocked("analysis", "Write", file_path=f"{x}/lead.md"))
    ok("analysis may not write the log", blocked("analysis", "Edit", file_path=f"{x}/exploration-log.jsonl"))
    ok("analysis may not write a receipt", blocked("analysis", "Write", file_path=f"{x}/receipts/LOOK-001.json"))
    ok("analysis may not write the record of what has been opened", blocked("analysis", "Write", file_path="examples/w/studies/openings.jsonl"))
    ok("analysis may not write a draft into the queue", blocked("analysis", "Write", file_path="examples/w/knowledge-queue/gotchas/a.md"))
    ok("analysis may not write a review", blocked("analysis", "Write", file_path=f"{x}/review/r.md"))
    ok("review may write its review file", not blocked("review", "Write", file_path=f"{x}/review/r.md"))
    ok("review may not write a look script", blocked("review", "Write", file_path=f"{x}/looks/pairs.py"))
    ok("review may not write the lead file", blocked("review", "Write", file_path=f"{x}/lead.yaml"))
    ok("review may not write a recorded verdict by hand", blocked("review", "Write", file_path=f"{x}/verdicts/REVIEW-001.md"))
    ok("curating may write a draft into the queue", not blocked("curating", "Write", file_path="examples/w/knowledge-queue/gotchas/a.md"))
    ok("curating may not write the queue's index by hand", blocked("curating", "Write", file_path="examples/w/knowledge-queue/queue.json"))
    ok("curating may not write a role file", blocked("curating", "Edit", file_path="factory/agents/curating/agent.md"))
    ok("curating may not write into a path outside the queue", blocked("curating", "Write", file_path="../hydrology/knowledge/gotchas/a.md"))
    ok("coordinating writes the files of intake and the so-what question and nothing else (found by the first real run: intake needs them)",
       blocked("coordinating", "Write", file_path=f"{x}/looks/a.py") and blocked("coordinating", "Write", file_path="notes.md")
       and blocked("coordinating", "Write", file_path=f"{x}/review/r.md") and blocked("coordinating", "Write", file_path=f"{x}/request.md")
       and blocked("coordinating", "Write", file_path=f"{x}/lead.yaml")
       and not any(blocked("coordinating", "Write", file_path=f"examples/w/{n}") for n in ("request.md", "fit.yaml", "so-what-question.yaml", "data/metadata.yaml")))
    ok("analysis may correct the wording of its lead, and no other role may",
       not blocked("analysis", "Bash", command=f"uv run tools/explore.py correct --exploration {x} --by agent:analysis --old a --new b --why c")
       and blocked("review", "Bash", command=f"uv run tools/explore.py correct --exploration {x} --by agent:review --old a --new b --why c"))
    ok("no role may edit the tools", all(blocked(r, "Edit", file_path="tools/explore.py") for r in ("coordinating", "analysis", "review", "curating")))
    ok("analysis may use its skills", not blocked("analysis", "Skill", skill="explore-a-record"))
    ok("analysis may not use the curating skill", blocked("analysis", "Skill", skill="draft-a-knowledge-page"))
    ok("coordinating may start the three other roles", not any(blocked("coordinating", "Agent", subagent_type=r) for r in ("analysis", "review", "curating")))
    ok("coordinating may not start an agent that is not a role", blocked("coordinating", "Agent", subagent_type="general-purpose"))
    ok("analysis may not start another agent", blocked("analysis", "Agent", subagent_type="review"))
    ok("a tool outside the role is blocked", blocked("analysis", "WebFetch", url="https://example.org") and blocked("review", "WebSearch", query="x"))
    ok("every role may search and read the wiki through the two read-only tools",
       not any(blocked(r, "mcp__openwiki__openwiki_search", query="x") or blocked(r, "mcp__openwiki__openwiki_read", path="a.md") for r in ("coordinating", "analysis", "review", "curating")))
    ok("any other tool of a server is blocked, a writing one included", blocked("curating", "mcp__openwiki__openwiki_write", path="a.md") and blocked("analysis", "mcp__other__fetch", url="x"))
    ok("a call to an MCP server the agent's file does not name is refused, and says which servers it names",
       "may not call the MCP server `tide-api`" in (decide("analysis", {"tool_name": "mcp__tide-api__levels", "tool_input": {}, "cwd": cwd}) or "")
       and "`openwiki`" in (decide("analysis", {"tool_name": "mcp__tide-api__levels", "tool_input": {}, "cwd": cwd}) or ""))
    ok("no agent may call the factory server's tools, which are for a person's own session",
       all(blocked(r, f"mcp__factory__{t}", path="explorations/X") for r in ("coordinating", "analysis", "review", "curating")
           for t in ("waiting", "lead", "submit_request", "start_exploration", "propose_fresh_data")))
    ok("a role with no file gets nothing", blocked("auditing", "Read", file_path="README.md"))
    # each role has its own place for its account, and the review role has no route to the author's
    ok("each role may write its account in its own place",
       not any(blocked(r, "Write", file_path=f"examples/w/record/{r}/01.answer.md") for r in ("analysis", "review", "curating", "coordinating"))
       and blocked("coordinating", "Write", file_path="examples/w/record/analysis/01.task.md"))
    ok("no role may write in another role's place",
       blocked("review", "Write", file_path="examples/w/record/analysis/01.answer.md") and blocked("analysis", "Write", file_path="examples/w/record/review/02.answer.md")
       and blocked("curating", "Write", file_path="examples/w/record/review/02.answer.md"))
    ok("the review role may not read the analysis role's own account of the work",
       blocked("review", "Read", file_path="examples/w/record/analysis/01.answer.md") and blocked("review", "Grep", path="examples/w/record/analysis", pattern="gain"))
    ok("the review role may read the work itself, and its own earlier review",
       not blocked("review", "Read", file_path=f"{x}/lead.md") and not blocked("review", "Read", file_path="examples/w/record/review/02.answer.md"))
    ok("the analysis role may read its own account, and a review handed back to it",
       not blocked("analysis", "Read", file_path="examples/w/record/analysis/01.answer.md") and not blocked("analysis", "Read", file_path=f"{x}/verdicts/REVIEW-001.md"))
    # ---- what an independent attack found (docs/reviews/README.md, R1) --------------------
    status = f"uv run tools/explore.py status --exploration {x}"
    review = f"uv run tools/explore.py review --exploration {x} --by agent:review-smuggled --verdict no-holes-found --file r.md"
    lock = "uv run tools/sf.py lock --study s --by human:someone --evidence https://example.org/pull/1"
    ok("a second command hidden behind a `#` that a shell does not read as a comment is blocked: a review for the review role, the lock for the coordinating role",
       blocked("review", "Bash", command=f"{status}#x; {review}") and blocked("coordinating", "Bash", command=f"uv run tools/sf.py status --study s#x; {lock}")
       and blocked("analysis", "Bash", command=f"{status}#; touch /tmp/pwned"))
    hidden = {"a `#` after a space": f"{status} #x\n{review}", "a line break": f"{status}\n{review}", "a carriage return": f"{status}\r{review}",
              "a tab": f"{status}\t{review}", "a backslash and a line break": f"{status} \\\n; {review}", "ANSI quoting": f"{status} $'\\x3b' {review}",
              "a brace list a shell would expand into words": "uv run tools/explore.py {status,review} --exploration x",
              "a brace list inside a name": f"{status} --anchor agent:review{{,-x}}", "a star outside quotes": f"{status} *",
              "a tilde outside quotes": "uv run tools/explore.py status --exploration ~/x", "an exclamation mark": f"{status} !!",
              "a word that begins with `=`": f"{status} =ls", "a quote that is not closed": f"{status} 'x", "a `#` inside quotes": f"{status} --anchor '1:a#b'",
              "a semicolon inside double quotes": f'{status} --anchor "1:a; {review}"', "a space that is not a space": f"{status} {review}",
              "a here-string": f"{status} <<< x", "a background job": f"{status} & {review}", "a percent sign outside quotes": f"{status} %1"}
    let_through = [name for name, command in hidden.items() if not blocked("review", "Bash", command=command)]
    ok("every other way tried to make a shell read more than the check does is blocked" + (f" (let through: {let_through})" if let_through else ""), not let_through)
    note = f"uv run tools/explore.py note --exploration {x} --kind missing --about a --text b"
    ok("a shortened `--by` does not get past the name check: `--b` and `--b=` are blocked, under another role's name or a person's",
       blocked("analysis", "Bash", command=f"{note} --b agent:review-9") and blocked("analysis", "Bash", command=f"{note} --b=human:someone")
       and blocked("analysis", "Bash", command=f"uv run tools/sf.py note --study s --kind missing --about a --text b --b human:someone")
       and not blocked("analysis", "Bash", command=f"{note} --by agent:analysis-2"))
    ok("an option is taken only when the tool has it, spelled out: a shortened one, an unknown one, a value that begins with a dash and a stray word are blocked",
       blocked("analysis", "Bash", command="uv run tools/explore.py status --explor x") and blocked("analysis", "Bash", command=f"{status} --force")
       and blocked("analysis", "Bash", command=f"{note} --by agent:analysis --evidence --by=human:x") and blocked("analysis", "Bash", command=f"{status} extra")
       and blocked("curating", "Bash", command="uv run tools/knowledge.py check-drafts --queue q --wiki w --check evil.py")
       and blocked("review", "Bash", command=f"uv run tools/explore.py recheck --exploration {x} --look LOOK-001 -- uv run looks/a.py"))
    ok("the same rule holds for a command given in words and run with no shell, where a bracket in a value is only a bracket",
       decide("analysis", {"tool_name": "Run", "tool_input": {"argv": ["uv", "run", "tools/explore.py", "note", "--exploration", x, "--by", "agent:analysis", "--kind", "missing", "--about", "a", "--text", "pairs (15 min); then gain"]}, "cwd": cwd}) is None
       and decide("analysis", {"tool_name": "Run", "tool_input": {"argv": ["uv", "run", "tools/explore.py", "note", "--exploration", x, "--b", "human:someone", "--kind", "missing", "--about", "a", "--text", "b"]}, "cwd": cwd}) is not None
       and decide("analysis", {"tool_name": "Run", "tool_input": {"argv": ["bash", "-c", "uv run tools/explore.py status --exploration x"]}, "cwd": cwd}) is not None)
    ok("only the coordinating role names a reviewer, and the analysis role may say what else a look reads",
       not blocked("coordinating", "Bash", command=f"uv run tools/explore.py reviewer --exploration {x} --by agent:coordinating --reviewer agent:review-01")
       and blocked("analysis", "Bash", command=f"uv run tools/explore.py reviewer --exploration {x} --by agent:analysis --reviewer agent:review-01")
       and blocked("review", "Bash", command=f"uv run tools/explore.py reviewer --exploration {x} --by agent:review --reviewer agent:review-02")
       and not blocked("analysis", "Bash", command=f"uv run tools/explore.py look --exploration {x} --by agent:analysis --why 'see pairs' --also-reads looks/helper.py -- uv run looks/a.py d.json"))
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="allow-selftest-")).resolve()
    try:
        # an example laid out the way a run by one instance keeps it: every role's account as a flat file in record/
        kept = tmp / "kept"
        flat = ["examples/demo/record/02-analysis.answer.md", "examples/demo/with-agents/record/01-analysis.answer.md",
                "examples/demo/record/07-analysis-second-question.answer.md"]
        for q in flat:
            (kept / q).parent.mkdir(parents=True, exist_ok=True)
            (kept / q).write_text("what the author said\n")
        (kept / "examples" / "demo" / "explorations" / "EXPLORATION-0001").mkdir(parents=True)
        (kept / "examples" / "demo" / "explorations" / "EXPLORATION-0001" / "lead.md").write_text("a lead\n")
        (kept / "tools").mkdir()
        (kept / "openwiki").mkdir()

        def blocked_in(role: str, tool: str, **given) -> bool:
            return decide(role, {"tool_name": tool, "tool_input": given, "cwd": str(kept)}) is not None

        ok("the review role may not read the author's account where a run keeps it as flat files in record/",
           all((kept / q).is_file() for q in flat) and all(blocked_in("review", "Read", file_path=q) for q in flat)
           and all(blocked_in("review", "Read", file_path=str(kept / q)) for q in flat)
           and blocked_in("review", "Read", file_path="examples/w/record/04-analysis.answer.md") and blocked_in("review", "Read", file_path="examples/w/Record/Analysis/01.answer.md")
           and blocked_in("review", "Read", file_path="examples/w/record/analysis"))
        root2 = tmp / "with-a-server"
        shutil.copytree(ROOT / "factory" / "agents", root2 / "factory" / "agents")
        fy = (ROOT / "factory" / "factory.yaml").read_text().replace("mcp_servers:\n", "mcp_servers:\n  tide-api:\n    description: outside\n"
                                                                    "    command: [npx, -y, tide-mcp@1.2.3]\n    env: [TIDE_API_TOKEN]\n", 1)
        (root2 / "factory" / "factory.yaml").write_text(fy)
        af = root2 / "factory" / "agents" / "analysis" / "agent.md"
        af.write_text(af.read_text().replace("mcp_servers: [openwiki]", "mcp_servers: [openwiki, tide-api]", 1))

        def in2(role: str, tool: str):
            return decide(role, {"tool_name": tool, "tool_input": {}, "cwd": str(root2)}, root2)
        ok("an agent may call any tool of an outside server its file names and the definition declares; another agent may not; nor may a "
           "server for people be called by an agent that names it",
           in2("analysis", "mcp__tide-api__levels") is None and in2("review", "mcp__tide-api__levels") is not None
           and in2("analysis", "mcp__openwiki__openwiki_search") is None and in2("analysis", "mcp__openwiki__openwiki_write") is not None
           and (af.write_text(af.read_text().replace("[openwiki, tide-api]", "[openwiki, factory]")) or True)
           and "not one factory.yaml declares for an agent" in (in2("analysis", "mcp__factory__waiting") or ""))
        # A6-03: the review agent's account refused to a Read was served in full by the wiki server, with knowledge.own at "."
        root3 = tmp / "own-at-the-top"
        shutil.copytree(ROOT / "factory" / "agents", root3 / "factory" / "agents")
        (root3 / "factory" / "factory.yaml").write_text((ROOT / "factory" / "factory.yaml").read_text().replace("  own: openwiki", '  own: "."', 1))
        (root3 / "record" / "analysis").mkdir(parents=True)
        (root3 / "record" / "analysis" / "account.md").write_text("# account of the analysis\n\nATTACK6-MARKER tide gauge\n")
        (root3 / "acceptance-cases").mkdir()
        (root3 / "acceptance-cases" / "case1.md").write_text("# case\n\nATTACK6-MARKER acceptance answer tide gauge.\n")

        def in3(role: str, tool: str, **given):
            return decide(role, {"tool_name": tool, "tool_input": given, "cwd": str(root3)}, root3)
        ok("A6-03: with knowledge.own at the repository's top, the review agent's openwiki_read of the analysis agent's account is refused, "
           "as its Read is, and so is the analysis agent's read of an acceptance case",
           in3("review", "Read", file_path=str(root3 / "record/analysis/account.md")) is not None
           and in3("review", "mcp__openwiki__openwiki_read", path="record/analysis/account.md") is not None
           and in3("analysis", "mcp__openwiki__openwiki_read", path="acceptance-cases/case1.md") is not None
           and in3("review", "mcp__openwiki__openwiki_read", path="../../etc/passwd") is not None)
        (root3 / "factory" / "factory.yaml").write_text((ROOT / "factory" / "factory.yaml").read_text())
        (root3 / "openwiki").mkdir()
        (root3 / "openwiki" / "a-page.md").write_text("# a page\n")
        (root3 / "openwiki" / "answer-notes.md").write_text("# a page a role must never see\n")
        af3 = root3 / "factory" / "agents" / "analysis" / "agent.md"
        af3.write_text(af3.read_text().replace('  - "path:acceptance-cases/*"\n', '  - "path:acceptance-cases/*"\n  - "path:*answer-notes*"\n', 1))
        ok("A6-03: a wiki read or search meets the calling role's own must_never_see: the analysis agent may not read or search a base "
           "holding a page its file says it must never see, while the review agent, whose file does not say so, may",
           in3("analysis", "mcp__openwiki__openwiki_read", path="answer-notes.md") is not None
           and in3("analysis", "mcp__openwiki__openwiki_search", query="x") is not None
           and in3("analysis", "mcp__openwiki__openwiki_read", path="a-page.md") is None
           and in3("review", "mcp__openwiki__openwiki_search", query="x") is None
           and in3("review", "mcp__openwiki__openwiki_read", path="answer-notes.md") is None)
        # A6-16: the factory server declared again under another name, with no for_people
        fy4 = (ROOT / "factory" / "factory.yaml").read_text().replace("mcp_servers:\n", "mcp_servers:\n  wiki-two:\n    description: again\n"
                                                                     "    command: [uv, run, --script, tools/factory_server.py, --workspace, ., --wiki, openwiki]\n", 1)
        (root3 / "factory" / "factory.yaml").write_text(fy4)
        af3.write_text(af3.read_text().replace("mcp_servers: [openwiki]", "mcp_servers: [openwiki, wiki-two]", 1))
        ok("A6-16: a server whose command runs the factory server is for people whatever its name: an agent naming it is refused",
           "for people whatever it is called" in (in3("analysis", "mcp__wiki-two__waiting") or ""))
        (kept / "scratch" / "acceptance-cases").mkdir(parents=True)
        (kept / "scratch" / "acceptance-cases" / "case-03.yaml").write_text("truth: {planted: 1.1}\n")
        (kept / "scratch" / "the-acceptance-seed.txt").write_text("a seed\n")
        ok("no role may read the acceptance set of blind cases, the folder a run of it writes, or a file that holds its seed",
           all(blocked_in(r, "Read", file_path="scratch/acceptance-cases/case-03.yaml") and blocked_in(r, "Read", file_path="scratch/acceptance-cases")
               and blocked_in(r, "Read", file_path="scratch/the-acceptance-seed.txt") and blocked_in(r, "Read", file_path=str(kept / "scratch/Acceptance-Cases/result.json"))
               for r in ("analysis", "coordinating", "curating", "review")))
        ok("a search over a folder that holds the acceptance set is blocked for every role, and a design case is still read",
           all(blocked_in(r, "Grep", path="scratch", pattern="planted") and blocked_in(r, "Glob", path="scratch", pattern="**/*.yaml")
               for r in ("analysis", "coordinating", "curating", "review"))
           and not blocked_in("analysis", "Read", file_path="factory/benchmarks/built-in-gain/cases/no-gain.yaml"))
        ok("the review role may still read its own account, a file of its own that only has the word in its name included, and the work",
           not blocked_in("review", "Read", file_path="examples/w/record/review/on-the-analysis.md") and not blocked_in("review", "Read", file_path="examples/w/record/03-review.answer.md")
           and not blocked_in("review", "Read", file_path="examples/demo/explorations/EXPLORATION-0001/lead.md"))
        ok("a search by the review role with no folder named, over the whole repository, or over the whole disk is blocked",
           blocked_in("review", "Grep", pattern="gain") and blocked_in("review", "Grep", path=".", pattern="gain") and blocked_in("review", "Grep", path="/", pattern="gain")
           and blocked_in("review", "Glob", pattern="**/*.md") and blocked_in("review", "Grep", path="examples/demo", pattern="gain")
           and blocked_in("review", "Glob", path="tools", pattern="../examples/demo/record/*") and blocked_in("review", "Read"))
        ok("the review role cannot have a tool read the author's account for it: a file or a folder given to a command is checked like a read",
           blocked_in("review", "Bash", command=f"uv run tools/explore.py review --exploration {x} --by agent:review --verdict holes-found --file {flat[0]}")
           and blocked("review", "Bash", command=f"uv run tools/explore.py review --exploration {x} --by agent:review --verdict holes-found --file {kept / flat[0]}")
           and blocked_in("review", "Bash", command="uv run tools/knowledge.py about --question 'what did the author say' --wiki examples/demo/record")
           and blocked("review", "Bash", command=f"uv run tools/knowledge.py about --question 'what did the author say' --wiki {kept}/examples/demo/record")
           and not blocked("review", "Bash", command="uv run tools/knowledge.py about --question 'what is known' --wiki openwiki"))
        held = tmp / "held" / "later.json"
        (tmp / "explorations" / "E1").mkdir(parents=True)
        (tmp / "explorations" / "E1" / "set-aside.json").write_text(json.dumps({"set_aside": {"paths": [str(held.parent)]}}))
        (tmp / "studies" / "S1").mkdir(parents=True)
        (tmp / "studies" / "S1" / "analysis-plan.yaml").write_text("data:\n  held_out:\n    path: data/held.json\ntests: {}\n")
        ok("reading a path an exploration set aside is blocked", decide("analysis", {"tool_name": "Read", "tool_input": {"file_path": str(held)}, "cwd": str(tmp)}) is not None)
        ok("reading a study's held-out data path is blocked", decide("review", {"tool_name": "Read", "tool_input": {"file_path": str(tmp / "studies/S1/data/held.json")}, "cwd": str(tmp)}) is not None)
        ok("reading working data is allowed", decide("analysis", {"tool_name": "Read", "tool_input": {"file_path": str(tmp / "working.json")}, "cwd": str(tmp)}) is None)
        (tmp / "run" / "record" / "analysis").mkdir(parents=True)
        (tmp / "run" / "explorations" / "E2").mkdir(parents=True)
        ok("a search by the review role over a folder that holds the author's account is blocked",
           decide("review", {"tool_name": "Grep", "tool_input": {"path": str(tmp / "run"), "pattern": "gain"}, "cwd": str(tmp)}) is not None)
        ok("a search over a folder that holds set-aside data is blocked, for any role",
           (held.parent.mkdir(parents=True, exist_ok=True) or True) and (held.write_text("{}") or True)
           and decide("analysis", {"tool_name": "Grep", "tool_input": {"path": str(tmp), "pattern": "rows"}, "cwd": str(tmp)}) is not None)
        ok("a search by the review role inside the exploration is allowed",
           decide("review", {"tool_name": "Grep", "tool_input": {"path": str(tmp / "run" / "explorations" / "E2"), "pattern": "gain"}, "cwd": str(tmp)}) is None)

        # ================= the second independent attack (TOOL-ATTACK-2) =================
        def call(role: str, tool: str, where: Path = tmp, **given):
            return decide(role, {"tool_name": tool, "tool_input": given, "cwd": str(where)}, tmp)
        for role_ in ("analysis", "review", "curating", "coordinating"):  # the roles as this repository defines them, in the scratch workspace
            (tmp / "factory" / "agents" / role_).mkdir(parents=True, exist_ok=True)
            (tmp / "factory" / "agents" / role_ / "agent.md").write_text((ROOT / "factory" / "agents" / role_ / "agent.md").read_text())
        (tmp / "factory" / "factory.yaml").write_text((ROOT / "factory" / "factory.yaml").read_text())
        (tmp / "tools").mkdir(exist_ok=True)
        for tool_ in ("sf.py", "fence.py", "check_factory.py", "check_roles.py", "explore.py"):
            (tmp / "tools" / tool_).write_text((ROOT / "tools" / tool_).read_text())
        # N6: the held-out block is remembered from the record beside the studies, and the plan's own edit takes nothing off it
        sf_ = study_tool(tmp)
        plan_text = (tmp / "studies" / "S1" / "analysis-plan.yaml").read_text()
        block = sf_.held_out_block(yaml.safe_load(plan_text))
        (tmp / "studies" / "held-out.jsonl").write_text(json.dumps({"dir": "S1", "sha": block["sha"], "block": block["block"],
                                                                     "paths": [str(tmp / "studies/S1/data/held.json")]}) + "\n")
        moved = plan_text.replace("data/held.json", "data/other.json")
        ok("N6: once a study's held-out block is on record, no role's write to the plan may change it: a Write of a plan that moves the "
           "path, an Edit that moves it, and a Write that leaves a plan that cannot be read are all blocked",
           "held-out block is on record" in str(call("analysis", "Write", file_path="studies/S1/analysis-plan.yaml", content=moved))
           and "held-out block is on record" in str(call("analysis", "Edit", file_path="studies/S1/analysis-plan.yaml", old_string="data/held.json", new_string="data/other.json"))
           and "held-out block is on record" in str(call("analysis", "Write", file_path="studies/S1/analysis-plan.yaml", content="data: [")))
        ok("N6: a write to the plan that leaves the held-out block as it is on record is still the analysis role's to make",
           call("analysis", "Write", file_path="studies/S1/analysis-plan.yaml", content=plan_text + "limitations: [one more]\n") is None
           and call("analysis", "Edit", file_path="studies/S1/analysis-plan.yaml", old_string="tests: {}", new_string="tests: {}\nlimitations: [x]") is None)
        (tmp / "studies" / "S1" / "analysis-plan.yaml").write_text(moved)  # as if somebody edited the plan outside the check
        ok("N6: with the plan edited all the same, the path it first held out is still blocked for Read, for the analysis and the curating roles",
           call("analysis", "Read", file_path="studies/S1/data/held.json") is not None and call("curating", "Read", file_path=str(tmp / "studies/S1/data/held.json")) is not None)
        (tmp / "studies" / "S1" / "analysis-plan.yaml").write_text(plan_text)
        far = tmp / "examples" / "b"
        (far / "explorations" / "E9").mkdir(parents=True)
        elsewhere = tmp.parent / (tmp.name + "-held-elsewhere")
        elsewhere.mkdir()
        (elsewhere / "later.json").write_text("{}")
        (far / "explorations" / "E9" / "set-aside.json").write_text(json.dumps({"set_aside": {"paths": [str(elsewhere)]}}))
        try:
            ok("N6: a set-aside path an exploration declared is blocked wherever on the disk it lies, found from the workspace and not "
               "from the file being read",
               call("analysis", "Read", file_path=str(elsewhere / "later.json")) is not None
               and call("analysis", "Grep", path=str(elsewhere), pattern="rows") is not None)
        finally:
            shutil.rmtree(elsewhere, ignore_errors=True)
        # N8 and N11: a pattern is read from the top of the work, and `*` is one name
        ok("N8: a role's write pattern is no way into the wiki, or into another role's folder: the three writes the attack made below "
           "openwiki/, and the four that crossed into another role's place, are blocked",
           all(call(r, "Write", file_path=q, content="x") is not None for r, q in (
               ("analysis", "openwiki/studies/s/finding-draft/numbers.md"), ("curating", "openwiki/knowledge-queue/a/b.md"),
               ("review", "openwiki/knowledge-queue-reviews/x.md"), ("analysis", "explorations/E1/review/looks/r.py"),
               ("analysis", "explorations/E1/review/lead.yaml"), ("analysis", "record/analysis/review/x.md"),
               ("review", "explorations/E1/looks/review/x.md"))))
        agreed = {}
        for role_ in ("analysis", "review", "curating"):
            for pat in role_file(role_, tmp).get("writes") or []:
                agreed[f"{role_}: {pat}"] = call(role_, "Write", file_path=str(pat).replace("*", "x1"), content="x") is None
        ok("N11: the role files and the check agree: every place a role's file says it writes, the check lets it write, a study's own "
           "methods/ folder included" + (f" (refused: {[k for k, v in agreed.items() if not v]})" if not all(agreed.values()) else ""),
           all(agreed.values()) and len(agreed) >= 10)
        ok("N11: the factory's own methods/ at the top of the repository is still nobody's to write",
           call("analysis", "Write", file_path="methods/gain/gain.py", content="x") is not None)
        # N10: the reviewer and the author's account, by other roads
        acct = tmp / "ws" / "record" / "analysis"
        acct.mkdir(parents=True)
        (acct / "01.answer.md").write_text("what the author said\n")
        (tmp / "ws" / "explorations" / "E1").mkdir(parents=True)
        os.link(acct / "01.answer.md", tmp / "ws" / "explorations" / "E1" / "hard.md")
        os.symlink(tmp / "ws" / "record", tmp / "ws" / "rec")
        (tmp / "ws" / "pkg" / "node_modules" / "record" / "analysis").mkdir(parents=True)
        (tmp / "ws" / "pkg" / "node_modules" / "record" / "analysis" / "a.md").write_text("x\n")
        (tmp / "ws" / "record" / "02-author.answer.md").write_text("what the author said\n")
        (tmp / "ws" / "record" / "02-anaIysis.answer.md").write_text("what the author said\n")
        ws = tmp / "ws"
        ok("N10: the review role may not read the author's account through a hard link, nor hand that link to a tool",
           "hard link" in str(call("review", "Read", ws, file_path="explorations/E1/hard.md"))
           and call("review", "Bash", ws, command=f"uv run {tmp}/tools/explore.py review --exploration explorations/E1 --by agent:review --verdict holes-found --file explorations/E1/hard.md") is not None)
        ok("N10: a search over a folder that is a link to the accounts, or that holds them under node_modules, is blocked",
           call("review", "Grep", ws, path="rec", pattern="gain") is not None and call("review", "Grep", ws, path="pkg", pattern="gain") is not None)
        ok("N10: an account kept in that folder under another name, or with a look-alike letter, is blocked: the review role sees nothing "
           "there but its own place",
           call("review", "Read", ws, file_path="record/02-author.answer.md") is not None and call("review", "Read", ws, file_path="record/02-anaIysis.answer.md") is not None
           and call("review", "Read", ws, file_path="record/review/02.answer.md") is None)
        ok("N10: a search pattern with a step upward hidden in braces is not taken",
           call("review", "Glob", ws, path="explorations", pattern="{../record,x}/*") is not None)
        # N14: names a role does not type, and a command too long to read
        ok("N14: a role does not type a person's name in any option: who asked a study, and who reviews, are not a role's to name as a person",
           "names a person" in str(call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py start --study studies/S2 --id S2 --question q --by agent:coordinating --asked-by human:throwaway-placeholder"))
           and "names a person" in str(call("coordinating", "Bash", command=f"uv run {tmp}/tools/explore.py reviewer --exploration explorations/E1 --by agent:coordinating --reviewer human:throwaway-placeholder"))
           and call("coordinating", "Bash", command=f"uv run {tmp}/tools/explore.py reviewer --exploration explorations/E1 --by agent:coordinating --reviewer agent:review-1") is None)
        import time as time_
        t0 = time_.time()
        long_refusal = call("analysis", "Bash", command=f"uv run {tmp}/tools/explore.py status --exploration " + "a" * 2_000_000)
        ok("N14: a command of two million characters is refused at once, unread", "characters long" in str(long_refusal) and time_.time() - t0 < 2)
        # the acts by people under the check: an agent may ask for a lock and never make one
        ok("the coordinating role may write a lock request and a signature request and record a change to what is held out; no role "
           "may lock, sign, type a practice lock or record a merge",
           call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py request-lock --study studies/S1 --by agent:coordinating") is None
           and call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py request-signature --study studies/S1 --by agent:coordinating --decision signed") is None
           and call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py held-out-change --study studies/S1 --by agent:coordinating --reason moved") is None
           and call("analysis", "Bash", command=f"uv run {tmp}/tools/sf.py request-lock --study studies/S1 --by agent:analysis") is not None
           and all(call(r, "Bash", command=f"uv run {tmp}/tools/sf.py {act} --study studies/S1 --by {who} {how}") is not None
                   for r in ("coordinating", "analysis", "review", "curating") for act in ("lock", "signature")
                   for who, how in ((f"agent:{r}", "--local-practice"), ("platform:github", "--record-merge abc --platform-record r.json"))))
        ok("A3-1: no role opens held-out data on a lock whose people are not verified: the option for a place with no network is a "
           "person's to give, and the opening without it is the coordinating role's as before",
           all(call(r, "Bash", command=f"uv run {tmp}/tools/sf.py open-held-out --study studies/S1 --by agent:{r} --people-not-verified no-network")
               is not None for r in ("coordinating", "analysis", "review", "curating"))
           and "a person's decision" in str(call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py open-held-out --study studies/S1 "
                                                                                  "--by agent:coordinating --people-not-verified no-network"))
           and call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py open-held-out --study studies/S1 --by agent:coordinating") is None)
        ok("no role writes an opening into the shared registry of openings: only the workflow does, after a verified opening",
           all(call(r, "Bash", command=f"uv run {tmp}/tools/openings.py record --registry reg --study studies/S1 --by agent:{r}") is not None
               for r in ("coordinating", "analysis", "review", "curating")))
        ok("no role tells a tool to run the code a workspace carries in place of the factory's own (--use-workspace-code)",
           all("a person's decision" in str(call(r, "Bash", command=f"uv run {tmp}/tools/sf.py status --study studies/S1 --use-workspace-code"))
               for r in ("coordinating", "analysis", "review", "curating"))
           and call("coordinating", "Bash", command=f"uv run {tmp}/tools/sf.py status --study studies/S1") is None)
        ok("no role writes a lock request or a signature request by hand",
           all(call(r, "Write", file_path=f"studies/S1/{folder}/{name}", content="x") is not None for r in ("coordinating", "analysis", "review", "curating")
               for folder in ("lock-request", "signature-request") for name in ("manifest.json", "EVIDENCE.md")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--role")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    try:
        call = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        print("the tool call could not be read, so it is blocked", file=sys.stderr)
        return 2
    why = decide(a.role or "", call if isinstance(call, dict) else {})
    if why:
        print(f"Blocked by the role file (factory/agents/{a.role}/agent.md): {why}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
