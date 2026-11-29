#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""render: the neutral role and skill files, as the files Claude Code reads.

`factory/agents/<name>/agent.md` and the skills (`factory/skills/*/`, shared, and
`factory/agents/<name>/skills/*/`, one agent's own) are the source. This script writes
`.claude/agents/<role>.md` and `.claude/skills/<name>/` from them, and
`--check` fails when what is on disk is not what the source renders to, so
the rendered files can be committed and can never quietly become the place
where a role is defined.

What a rendered agent file carries:

  tools     the tools the role needs and no others: Read, Glob and Grep
            always; Bash when `may_call` names a command; Write and Edit
            when `writes` is not empty; Skill when it names a skill;
            Agent(<roles>) when it names roles to start
  skills    the role's skills, loaded when the role starts
  the wiki  the two read-only wiki tools, openwiki_search and openwiki_read,
            from the server named `openwiki` in `.mcp.json`, which this
            script also writes: by default this package's own read-only
            server on every knowledge base the definition declares
            (`openwiki/` and each referenced base; the OpenWiki tool's
            server can be named there in its place)
  the factory  `.mcp.json` also names the server `factory`
            (tools/factory_server.py on this repository as its one workspace):
            the read and intake tools a scientist's own Claude session uses. No
            rendered agent is given its tools, and the per-call check blocks
            them for every agent
  hooks     one PreToolUse hook on every tool call: allow.py, which reads
            the role file and blocks what it does not allow
  the body  the role file's front matter set out in words, then its
            instructions unchanged

Usage: render.py            write the rendered files
       render.py --check    fail when the rendered files are missing, stale or have extras
       render.py --selftest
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

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent.parent  # the repository: this file is in factory/harnesses/<harness>/
NOTICE = ("<!-- Rendered from factory/agents/{name}/agent.md by factory/harnesses/claude-code/render.py. Do not edit this file: "
          "edit the role file and render again. `render.py --check` fails when the two differ. -->")
WIKI_TOOLS = ("mcp__openwiki__openwiki_search", "mcp__openwiki__openwiki_read")  # the two read-only wiki tools, from whichever server is named openwiki
MCP = {"mcpServers": {"openwiki": {"command": "uv", "args": ["run", "--no-config", "--script", "tools/wiki_server.py", "--factory", "factory"]},
                      "factory": {"command": "uv", "args": ["run", "--no-config", "--script", "tools/factory_server.py", "--workspace", ".", "--wiki", "openwiki"]}}}
HOOK = 'uv run --no-config --script "$CLAUDE_PROJECT_DIR/factory/harnesses/claude-code/allow.py" --role {name}'


def load(path: Path) -> tuple:
    text = path.read_text(encoding="utf-8")
    end = text.find("\n---\n", 4)
    if not text.startswith("---\n") or end < 0:
        raise ValueError(f"{path} has no front matter")
    fm = yaml.safe_load(text[4:end])
    if not isinstance(fm, dict):
        raise ValueError(f"{path}: the front matter is not a mapping")
    return fm, text[end + 5:]


def servers(root: Path) -> dict:
    """The MCP servers the definition declares (`mcp_servers` in factory.yaml), by name."""
    try:
        got = yaml.safe_load((root / "factory" / "factory.yaml").read_text(encoding="utf-8")).get("mcp_servers")
    except (OSError, yaml.YAMLError, AttributeError):
        got = None
    return got if isinstance(got, dict) else {}


def mcp_json(root: Path) -> dict:
    """`.mcp.json`: every server the definition declares, as Claude Code starts it. A credential is named, never given: Claude
    Code puts the variable's value from the environment in place of `${NAME}` when it starts the server."""
    out = {}
    for name, sv in servers(root).items():
        if not isinstance(sv, dict):
            continue
        if sv.get("command"):
            entry = {"command": str(sv["command"][0]), "args": [str(w) for w in sv["command"][1:]]}
            if sv.get("env"):
                entry["env"] = {str(n): "${" + str(n) + "}" for n in sv["env"]}
        else:
            entry = {"type": "http", "url": str(sv.get("url"))}
        out[str(name)] = entry
    return {"mcpServers": out}


def server_tools(fm: dict, declared: dict | None) -> list:
    """The MCP tools an agent may call: each tool its servers list, or the whole server where it lists none."""
    if declared is None:  # no definition to read (a rendering in isolation): the two read-only wiki tools, as before servers were declared
        return list(WIKI_TOOLS)
    out = []
    for n in fm.get("mcp_servers") or []:
        sv = declared.get(n) if isinstance(declared.get(n), dict) else {}
        out += [f"mcp__{n}__{t}" for t in sv.get("tools") or []] or [f"mcp__{n}"]
    return out


def tools_for(fm: dict, declared: dict | None = None) -> list:
    calls = [str(c) for c in fm.get("may_call") or []]
    tools = ["Read", "Glob", "Grep", *server_tools(fm, declared)]
    if any(not c.startswith(("skill:", "role:")) for c in calls):
        tools.append("Bash")
    if fm.get("writes"):
        tools += ["Write", "Edit"]
    if any(c.startswith("skill:") for c in calls):
        tools.append("Skill")
    roles = [c[5:] for c in calls if c.startswith("role:")]
    if roles:
        tools.append(f"Agent({', '.join(roles)})")
    return tools


def bullets(items) -> str:
    out = []
    for x in items or []:
        if isinstance(x, dict):
            out.append(f"- to {x.get('to')}: {x.get('what')}")
        else:
            out.append(f"- {x}")
    return "\n".join(out) or "- nothing"


def render_agent(name: str, fm: dict, body: str, default: dict | None = None, declared: dict | None = None) -> str:
    calls = [str(c) for c in fm.get("may_call") or []]
    skills = [c[6:] for c in calls if c.startswith("skill:")]
    model = fm.get("model") or (default or {}).get("model")
    head = {"name": name, "description": str(fm["description"]), "tools": ", ".join(tools_for(fm, declared))}
    if declared is not None and fm.get("mcp_servers"):  # the agent's own servers, and no other: the per-call check holds the rest
        head["mcpServers"] = [str(n) for n in fm["mcp_servers"]]
    if model:  # the model the agent's file declares; Claude Code is asked for it, and nothing here proves which model answered
        head["model"] = str(model)
    if skills:
        head["skills"] = skills
    head["hooks"] = {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": HOOK.format(name=name)}]}]}
    commands = [f"`uv run {c}`" for c in calls if not c.startswith(("skill:", "role:"))]
    words = [
        "---", yaml.safe_dump(head, sort_keys=False, width=1000, allow_unicode=True).rstrip(), "---", "",
        NOTICE.format(name=name), "",
        "## What the role file allows", "",
        f"You are the {name} agent of a science factory. You act under the name `agent:{name}` (or `agent:{name}-<suffix>` "
        "when the coordinating agent gives you one) in every `--by`"
        + (f", and you give `--model {model}` beside it: the model this file asks Claude Code to run you as, which the log records "
           "and nothing checks, so say it truthfully and say so if you know you are another" if model else "") + ". Run every command from the repository root. "
        "Each tool call you make is checked against your role file before it runs, and what the file does not allow is blocked.", "",
        "**You may call:** " + (", ".join(commands) or "no commands") + ".", "",
        "**Skills:** " + (", ".join(f"`{s}`" for s in skills) or "none") + ".", "",
        "**MCP servers:** " + (", ".join(f"`{n}`" for n in fm.get("mcp_servers") or []) or "none") + ". A tool of any other server is blocked.", "",
        "**Roles you may start:** " + (", ".join(c[5:] for c in calls if c.startswith("role:")) or "none") + ".", "",
        "**You must never see:**", "", bullets(fm.get("must_never_see")), "",
        "**You read:**", "", bullets(fm.get("reads")), "",
        "**You write (path patterns):**", "", bullets(fm.get("writes")), "",
        "**You hand on:**", "", bullets(fm.get("hands_on")), "",
        body.strip(), ""]
    return "\n".join(words)


def defaults(root: Path) -> dict:
    """What an agent gets when its own file does not say: `agentDefaults` in factory.yaml."""
    try:
        d = yaml.safe_load((root / "factory" / "factory.yaml").read_text(encoding="utf-8")).get("agentDefaults")
    except (OSError, yaml.YAMLError, AttributeError):
        d = None
    return d if isinstance(d, dict) else {}


def extensions_module():
    """This package's tools/extensions.py, loaded from its source: where a referenced skill's vendored copy is."""
    if "extensions" not in sys.modules:
        import importlib.machinery
        import importlib.util
        path = ROOT / "tools" / "extensions.py"

        class _SourceOnly(importlib.machinery.SourceFileLoader):
            def get_code(self, fullname):
                return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)
        spec = importlib.util.spec_from_file_location("extensions", path, loader=_SourceOnly("extensions", str(path)))
        mod = importlib.util.module_from_spec(spec)
        sys.modules["extensions"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["extensions"]


def skill_folders(root: Path) -> list:
    """Every skill of the definition: the shared ones, each agent's own, and those references include, from their
    vendored copies (factory/vendor/; one that `replaces` a local skill in its place). Claude Code keeps them in one flat
    folder, so a skill's name is its folder's name whichever scope it sits in (the validator refuses two of one name)."""
    found = [(name, folder) for name, (_scope, folder) in extensions_module().skill_dirs(root / "factory").items() if (folder / "SKILL.md").is_file()]
    return [folder for _name, folder in sorted(found)]


def rendered(root: Path) -> dict:
    """Every file the harness owns under .claude/, by path from the repository, with its bytes."""
    out = {}
    for path in sorted((root / "factory" / "agents").glob("*/agent.md")):
        fm, body = load(path)
        out[f".claude/agents/{path.parent.name}.md"] = render_agent(path.parent.name, fm, body, defaults(root), servers(root)).encode()
    out[".mcp.json"] = (json.dumps(mcp_json(root), indent=1) + "\n").encode()
    for skill in skill_folders(root):
        for f in sorted(q for q in skill.rglob("*") if q.is_file() and "__pycache__" not in q.parts):
            out[f".claude/skills/{skill.name}/{f.relative_to(skill).as_posix()}"] = f.read_bytes()
    return out


def on_disk(root: Path) -> dict:
    out = {}
    if (root / ".mcp.json").is_file():
        out[".mcp.json"] = (root / ".mcp.json").read_bytes()
    for sub in ("agents", "skills"):
        base = root / ".claude" / sub
        if base.is_dir():
            for f in sorted(q for q in base.rglob("*") if q.is_file() and "__pycache__" not in q.parts):
                out[f.relative_to(root).as_posix()] = f.read_bytes()
    return out


def drift(root: Path) -> list:
    want, have = rendered(root), on_disk(root)
    p = [f"{k} is missing: render again" for k in want if k not in have]
    p += [f"{k} is not what the source renders to: it was edited by hand, or the source changed and was not rendered" for k in want if k in have and have[k] != want[k]]
    p += [f"{k} has no source in factory/agents/ or the skills folders: a role or a skill defined only in the platform's files is not part of the factory" for k in have if k not in want]
    return p


def write(root: Path) -> int:
    want = rendered(root)
    for sub in ("agents", "skills"):
        shutil.rmtree(root / ".claude" / sub, ignore_errors=True)
    for rel, data in want.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
    return len(want)


def selftest() -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="render-selftest-")).resolve()
    try:
        for sub in ("agents", "skills"):
            shutil.copytree(ROOT / "factory" / sub, tmp / "factory" / sub, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "factory" / "factory.yaml", tmp / "factory" / "factory.yaml")
        results.append(("before rendering, the check fails", any("is missing" in q for q in drift(tmp))))
        n = write(tmp)
        results.append(("after rendering, the check passes", n > 0 and drift(tmp) == []))
        agent = (tmp / ".claude/agents/review.md").read_text()
        results.append(("the review role gets no Write outside its pattern and no Agent tool", "tools: Read, Glob, Grep, mcp__openwiki__openwiki_search, mcp__openwiki__openwiki_read, Bash, Write, Edit, Skill\n" in agent and "Agent(" not in agent))
        coord = (tmp / ".claude/agents/coordinating.md").read_text()
        results.append(("the coordinating role gets Write for the files of intake its file lists, its one skill (the fit note), and may start the three other roles",
                        "tools: Read, Glob, Grep, mcp__openwiki__openwiki_search, mcp__openwiki__openwiki_read, Bash, Write, Edit, Skill, Agent(analysis, review, curating)\n" in coord))
        results.append(("every rendered role carries the hook that reads its role file",
                        all("allow.py\" --role " + p.stem in p.read_text() for p in (tmp / ".claude/agents").glob("*.md"))))
        results.append(("a rendered role carries the model its file declares, and one that declares none carries the default",
                        "\nmodel: claude-opus-5-5\n" in agent.split("\n---\n")[0] and "\nmodel: claude-sonnet-5-5\n" in coord.split("\n---\n")[0]
                        and "model" not in render_agent("x", {"description": "d"}, "body")
                        and "\nmodel: m-1\n" in render_agent("x", {"description": "d"}, "body", {"model": "m-1"})))
        results.append(("a rendered role names its source and says not to edit it", "Rendered from factory/agents/review/agent.md" in agent))
        mcp = json.loads((tmp / ".mcp.json").read_text())["mcpServers"]
        results.append(("the factory server is named for a person's own session, and no rendered agent is given its tools",
                        mcp["factory"]["args"][:4] == ["run", "--no-config", "--script", "tools/factory_server.py"] and "openwiki" in mcp
                        and not any("mcp__factory" in q.read_text() for q in (tmp / ".claude/agents").glob("*.md"))))
        (tmp / ".claude/agents/review.md").write_text(agent.replace("Write, Edit, Skill\n", "Write, Edit, Skill, WebFetch\n"))
        results.append(("a rendered file edited by hand fails the check", any("not what the source renders to" in q for q in drift(tmp))))
        write(tmp)
        role = tmp / "factory/agents/analysis/agent.md"
        role.write_text(role.read_text().replace('  - "tools/explore.py look"\n', ""))
        results.append(("a role file changed without rendering fails the check", any(".claude/agents/analysis.md is not what" in q for q in drift(tmp))))
        write(tmp)
        (tmp / ".claude/agents/helper.md").write_text("---\nname: helper\ndescription: defined only here\n---\n")
        results.append(("a role defined only in the platform's files fails the check", any("helper.md has no source" in q for q in drift(tmp))))
        write(tmp)
        (tmp / "factory/agents/review/skills/review-work/SKILL.md").write_text((tmp / "factory/agents/review/skills/review-work/SKILL.md").read_text() + "\nMore.\n")
        results.append(("a skill changed without rendering fails the check", any("review-work/SKILL.md is not what" in q for q in drift(tmp))))
        write(tmp)
        (tmp / ".claude/skills/extra").mkdir()
        (tmp / ".claude/skills/extra/SKILL.md").write_text("---\nname: extra\ndescription: x\n---\n")
        results.append(("a skill defined only in the platform's files fails the check", any("extra/SKILL.md has no source" in q for q in drift(tmp))))
        fy = tmp / "factory/factory.yaml"
        fy.write_text(fy.read_text().replace("mcp_servers:\n", "mcp_servers:\n  tide-api:\n    description: an outside server\n"
                                              "    command: [npx, -y, tide-mcp@1.2.3]\n    package: {name: tide-mcp, version: 1.2.3, registry: npm}\n"
                                              "    env: [TIDE_API_TOKEN]\n", 1))
        role = tmp / "factory/agents/analysis/agent.md"
        role.write_text(role.read_text().replace("mcp_servers: [openwiki]", "mcp_servers: [openwiki, tide-api]", 1))
        got = rendered(tmp)
        mcp = json.loads(got[".mcp.json"])["mcpServers"]
        results.append(("each agent is rendered with its own MCP servers only, and a credential is named in .mcp.json, never given",
                        "mcp__tide-api" in got[".claude/agents/analysis.md"].decode().split("\n---\n")[0]
                        and "mcpServers:\n- openwiki\n- tide-api" in got[".claude/agents/analysis.md"].decode()
                        and "tide-api" not in got[".claude/agents/review.md"].decode()
                        and mcp["tide-api"]["env"] == {"TIDE_API_TOKEN": "${TIDE_API_TOKEN}"} and mcp["tide-api"]["args"] == ["-y", "tide-mcp@1.2.3"]))
        write(tmp)
        vend = tmp / "factory/vendor/agents/review/skills/borrowed"
        (vend / "review-work").mkdir(parents=True)
        (vend / "review-work/SKILL.md").write_text("---\nname: review-work\ndescription: from elsewhere\n---\n\nThe referenced one.\n")
        (vend / "VENDORED.json").write_text("{}\n")
        (tmp / "factory/agents/review/skills/borrowed.yaml").write_text("source: {repository: https://github.com/o/r}\ncommit: " + "a" * 40
                                                                      + "\ninclude: [review-work]\nreplaces: [review-work]\n")
        results.append(("a skill a reference includes, in place of the local one it replaces, is rendered from its vendored copy",
                        rendered(tmp)[".claude/skills/review-work/SKILL.md"] == (vend / "review-work/SKILL.md").read_bytes()
                        and any(".claude/skills/review-work/SKILL.md is not what" in q for q in drift(tmp))))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.check:
        found = drift(ROOT)
        for q in found:
            print("render --check:", q)
        print(f"render --check: {'FAIL' if found else 'PASS'} ({len(rendered(ROOT))} rendered files)")
        return 1 if found else 0
    print(f"rendered {write(ROOT)} files: .claude/agents, .claude/skills and .mcp.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
