#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""wiki_server: a read-only server for a wiki directory, with the two tool names OpenWiki uses.

It speaks the Model Context Protocol over standard input and output and
offers exactly two tools, both read-only, both local, neither calling a
model:

  openwiki_search   ranked, compact results for a query: for each page its
                    path, title, status, who signed it and why it matched
  openwiki_read     a page in full, or one section of it by heading

There is no tool that writes, and the server opens no file outside the
wiki directories it was started on. The search is knowledge.py's `about`,
so the server and the command line give the same answer.

Several bases (`--factory DIR`): every knowledge base the definition declares,
this repository's own and each referenced one from its vendored copy
(tools/extensions.py). Every result names the base it came from and its
commit, and who signed the page in that base; `openwiki_read` takes the base
by name (`base`), and says the same of the page it returns.

Why it exists. The OpenWiki tool is described (its repository's README,
as relayed to this project) as serving a wiki through two read-only tools
of these names. An agent whose instructions say "use openwiki_search,
then openwiki_read" can then be given either that tool's server or this
one. What is this project's guess: the arguments (`query` and `limit`;
`path` and `section`) and the shape of the results. The real tool's may
differ; this was not run against it.

Usage: wiki_server.py --wiki DIR      serve one base (newline-delimited JSON-RPC 2.0 on stdin and stdout)
       wiki_server.py --factory DIR   serve every base a definition declares
       wiki_server.py --selftest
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
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402


class _SourceOnly(importlib.machinery.SourceFileLoader):
    """A module of this factory is loaded from its source text, compiled here, and never from cached bytecode beside it."""

    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


def _source_spec(name, path):
    return importlib.util.spec_from_file_location(name, path, loader=_SourceOnly(name, str(path)))


sys.dont_write_bytecode = True  # the server loads knowledge.py from beside it and leaves no bytecode folder in the package

HERE = Path(__file__).resolve().parent
PROTOCOL = "2024-11-05"
TOOLS = [
    {"name": "openwiki_search",
     "description": "Search the wiki. Returns the pages that bear on a query, best first, each with its path, title, status and who signed it. Read-only.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "description": "the question or words to search by"},
                                                     "limit": {"type": "integer", "description": "how many pages at most (default 8)"}},
                     "required": ["query"]}},
    {"name": "openwiki_read",
     "description": "Read one wiki page in full, or one section of it. Read-only.",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string", "description": "the page's path below the wiki, as search returns it"},
                                                     "section": {"type": "string", "description": "a heading of the page; omit for the whole page"},
                                                     "base": {"type": "string", "description": "the base the page is in, as search names it; omit for the first"}},
                     "required": ["path"]}},
]


def knowledge():
    spec = _source_spec("knowledge", HERE / "knowledge.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["knowledge"] = mod
    spec.loader.exec_module(mod)
    return mod


def bases_of(wikis) -> list:
    return [Path(w).resolve() for w in (wikis if isinstance(wikis, (list, tuple)) else [wikis])]


def search(wikis, query: str, limit: int = 8) -> str:
    k, bases = knowledge(), bases_of(wikis)
    try:
        found = k.about(query, bases, limit=max(1, min(int(limit or 8), 25)))
    except k.Refused as r:
        return f"no search: {r}"
    if not found:
        return "nothing in the wiki bears on this query. That is a result: say so."
    lines = []
    for c in found:
        root = next(b for b in bases if Path(c["file"]).is_relative_to(b))
        rel = Path(c["file"]).relative_to(root).as_posix()
        signed = (f"signed by {', '.join(c['signed_by'])} in the base {c['base']} ({k.NO_STEWARD_LIST})" if c["signed"] else f"NOT SIGNED in the base {c['base']}: working memory")
        lines.append(f"{rel} | {c['title']} | status {c['status'] or 'not stated'} | {signed} | {c['why']} | base {c['base']} at commit "
                     f"{str(c['base_commit'] or 'none')[:12]} ({c['base_source']})")
    return "\n".join(lines)


def provenance(wikis, path: str, base: str | None = None) -> str:
    """Which base a page is read from, at which commit, and who signed it there."""
    root = pick(wikis, base)
    if root is None:
        return f"no base named {base}"
    k = knowledge()
    info = k.extensions_module().base_info(root)
    f = (root / str(path)).resolve()
    signed, people = (False, [])
    if f.is_file() and f.is_relative_to(root):
        fm, body = k.front_matter(f)
        signed, people = k.signed_by(fm or {}, body)
    return (f"from the base {info['name']} ({info['source']}), commit {str(info.get('commit') or 'none')[:12]}; "
            + (f"signed in this base by {', '.join(people)} ({k.NO_STEWARD_LIST})" if signed else "NOT SIGNED in this base: working memory"))


def pick(wikis, base: str | None):
    bases = bases_of(wikis)
    if not base:
        return bases[0]
    k = knowledge()
    return next((b for b in bases if k.extensions_module().base_info(b)["name"] == str(base)), None)


def read(wikis, path: str, section: str | None = None, base: str | None = None) -> str:
    root = pick(wikis, base)
    if root is None:
        return f"no base named {base} is served here"
    f = (root / str(path)).resolve()
    if not f.is_relative_to(root) or not f.is_file() or f.suffix != ".md" or any(part.startswith(".") for part in f.relative_to(root).parts):
        return f"no such page in the wiki: {path}"
    text = f.read_text(encoding="utf-8")
    if not section:
        return text
    want = " ".join(str(section).casefold().split())
    lines, out, level = text.split("\n"), [], None
    for ln in lines:
        m = re.match(r"^(#+)\s+(.*?)\s*$", ln)
        if m and level is None and " ".join(m.group(2).casefold().split()) == want:
            level = len(m.group(1))
            out.append(ln)
        elif m and level is not None and len(m.group(1)) <= level:
            break
        elif level is not None:
            out.append(ln)
    return "\n".join(out) if out else f"the page {path} has no section headed `{section}`"


def answer(wiki: Path, msg: dict) -> dict | None:
    """The reply to one message, or None for a notification."""
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": {"name": "science-factory-wiki", "version": "0.1.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name == "openwiki_search":
            text = search(wiki, str(args.get("query") or ""), args.get("limit") or 8)
        elif name == "openwiki_read":
            text = read(wiki, str(args.get("path") or ""), args.get("section"), args.get("base"))
            return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": text},
                                                                         {"type": "text", "text": provenance(wiki, str(args.get("path") or ""), args.get("base"))}],
                                                             "isError": False}}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"no such tool: {name}. This server has openwiki_search and openwiki_read, and nothing that writes"}}
        result = {"content": [{"type": "text", "text": text}], "isError": False}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(wiki: Path) -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            reply = answer(wiki, msg) if isinstance(msg, dict) else None
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
    return 0


def selftest() -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="wiki-server-")).resolve()
    try:
        wiki = tmp / "openwiki"
        wiki.mkdir()
        (wiki / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# toy\n')
        (wiki / "tide-gauge-drift.md").write_text("---\ntype: pitfall\nstatus: draft\n---\n\n# The harbour tide gauge drifts in summer\n\nIt reads high in warm months. See [the sensor](sensor.md).\n\n## What to do\n\nCompare changes.\n\n## Why\n\nNot known.\n")
        (wiki / "sensor.md").write_text("---\ntype: dataset\nstatus: stable\nverified: { by: human:toy-steward, at: 2026-01-02T00:00:00Z }\n---\n\n# The harbour pressure sensor\n\nA pressure sensor on the harbour quay, beside the tide gauge.\n")
        (wiki / ".claims").mkdir()
        (wiki / ".claims" / "x.md").write_text("# managed by another tool\n\nharbour tide gauge\n")
        (tmp / "secret.md").write_text("# outside the wiki\n")
        sent = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "openwiki_search", "arguments": {"query": "Does the harbour tide gauge drift in warm months?"}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "openwiki_read", "arguments": {"path": "tide-gauge-drift.md", "section": "What to do"}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "openwiki_read", "arguments": {"path": "../secret.md"}}},
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "openwiki_write", "arguments": {"path": "x.md", "text": "y"}}},
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "openwiki_read", "arguments": {"path": "sensor.md"}}},
                {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "openwiki_read", "arguments": {"path": ".claims/x.md"}}}]
        before = sorted((p.as_posix(), p.read_bytes()) for p in tmp.rglob("*") if p.is_file())
        done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--wiki", str(wiki)], input="\n".join(json.dumps(m) for m in sent) + "\n",
                              capture_output=True, text=True)
        got = {r["id"]: r for r in (json.loads(ln) for ln in done.stdout.splitlines() if ln.strip())}

        def text(i):
            return got[i]["result"]["content"][0]["text"]

        results.append(("it answers the handshake and stays silent on a notification", got[1]["result"]["protocolVersion"] == PROTOCOL and len(got) == 8))
        results.append(("it offers exactly two tools, openwiki_search and openwiki_read", [t["name"] for t in got[2]["result"]["tools"]] == ["openwiki_search", "openwiki_read"]))
        results.append(("search returns the page that bears on the query first, marked as working memory",
                        text(3).splitlines()[0].startswith("tide-gauge-drift.md |") and "NOT SIGNED" in text(3).splitlines()[0]))
        results.append(("search says who signed a signed page", any(ln.startswith("sensor.md") and "signed by human:toy-steward" in ln for ln in text(3).splitlines())))
        results.append(("search does not list files another tool manages", ".claims" not in text(3)))
        results.append(("read returns one section when asked for it", text(4).startswith("## What to do") and "Compare changes." in text(4) and "Not known" not in text(4)))
        results.append(("read returns a whole page, front matter included, so its own signature lines can be seen", "verified:" in text(7) and "pressure sensor" in text(7)))
        results.append(("read refuses a path outside the wiki", "no such page" in text(5)))
        results.append(("read refuses a file another tool manages", "no such page" in text(8)))
        results.append(("a tool that writes does not exist", "error" in got[6] and "nothing that writes" in got[6]["error"]["message"]))
        results.append(("serving changed no file", before == sorted((p.as_posix(), p.read_bytes()) for p in tmp.rglob("*") if p.is_file())))
        k = knowledge()
        results.append(("the server's search and knowledge.py give the same pages in the same order",
                        [ln.split(" | ")[0] for ln in text(3).splitlines()]
                        == [Path(c["file"]).name for c in k.about("Does the harbour tide gauge drift in warm months?", [wiki], limit=8)]))
        other = tmp / "another-base"
        other.mkdir()
        (other / "sensor.md").write_text("---\ntype: dataset\nstatus: stable\n---\n\n# The harbour pressure sensor\n\nA copy nobody signed here.\n")
        both = [wiki, other]
        found = answer(both, {"id": 1, "method": "tools/call", "params": {"name": "openwiki_search", "arguments": {"query": "the harbour pressure sensor"}}})
        lines = found["result"]["content"][0]["text"].splitlines()
        mine = [ln for ln in lines if ln.startswith("sensor.md") and "base openwiki at commit" in ln]
        theirs = [ln for ln in lines if ln.startswith("sensor.md") and "base another-base at commit" in ln]
        results.append(("served together, the same page in two bases is listed twice, each with its base, and signed only where its own lines sign it",
                        len(mine) == 1 and len(theirs) == 1 and "signed by human:toy-steward in the base openwiki" in mine[0]
                        and "NOT SIGNED in the base another-base" in theirs[0]))
        got2 = answer(both, {"id": 2, "method": "tools/call", "params": {"name": "openwiki_read", "arguments": {"path": "sensor.md", "base": "another-base"}}})
        results.append(("read takes the base by name and says which base the page came from and that it is not signed there",
                        "A copy nobody signed here." in got2["result"]["content"][0]["text"]
                        and "from the base another-base" in got2["result"]["content"][1]["text"]
                        and "NOT SIGNED in this base" in got2["result"]["content"][1]["text"]))
        # A6-03: knowledge.own at the repository's top made the server read every file of the repository, an account and acceptance
        # cases included. Now such a base is refused before anything is served, and a page is a Markdown file of a declared base.
        import shutil as _sh
        repo = tmp / "repo"
        _sh.copytree(HERE.parent / "factory", repo / "factory", ignore=_sh.ignore_patterns("__pycache__"))
        fy = repo / "factory" / "factory.yaml"
        fy.write_text(fy.read_text().replace("  own: openwiki", '  own: "."', 1))
        (repo / "record" / "analysis").mkdir(parents=True)
        (repo / "record" / "analysis" / "account.md").write_text("# account of the analysis\n\nATTACK6-MARKER tide gauge\n")
        try:
            k.bases_of(repo / "factory")
            served = "served"
        except k.Refused as r:
            served = str(r)
        results.append(("A6-03: a definition whose own base is the repository's top is served nothing, and says why",
                        "is not a knowledge base" in served and "repository's top" in served))
        for own_ in ("record", "openwiki"):
            fy.write_text(fy.read_text().replace('  own: "."', f"  own: {own_}", 1).replace("  own: record", f"  own: {own_}", 1))
        (repo / "openwiki").mkdir()
        (repo / "openwiki" / "page.md").write_text("# a page\n")
        (repo / "openwiki" / "notes.txt").write_text("not a page\n")
        try:
            k.bases_of(repo / "factory")
            txt = "served"
        except k.Refused as r:
            txt = str(r)
        (repo / "openwiki" / "notes.txt").unlink()
        (repo / "openwiki" / "data.md.csv").write_text("x\n")
        results.append(("A6-03: a base holding a file that is no page is refused; a read of a file that is not Markdown finds no page",
                        "neither a Markdown page nor a figure" in txt and "no such page" in read([repo / "openwiki"], "data.md.csv")))
        results.append(("loading the knowledge helpers leaves no bytecode folder beside the tools", not (HERE / "__pycache__").exists()))
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--wiki", type=Path, default=None)
    ap.add_argument("--factory", type=Path, default=None, help="serve every knowledge base this definition declares")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.factory:
        try:
            wikis = knowledge().bases_of(a.factory)
        except Exception as e:  # a base that is declared and not there: said, and nothing is served
            print(f"{e}", file=sys.stderr)
            return 2
    else:
        wikis = [a.wiki or HERE.parent / "openwiki"]
    for w in wikis:
        if not Path(w).is_dir():
            print(f"{w} is not a directory", file=sys.stderr)
            return 2
    return serve(wikis)


if __name__ == "__main__":
    sys.exit(main())
