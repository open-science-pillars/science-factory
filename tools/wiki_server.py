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
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import importlib.util  # noqa: E402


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


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/wiki_server.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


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
