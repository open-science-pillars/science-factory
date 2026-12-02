# The self-test of tools/wiki_server.py, moved out of it unchanged. Not a tool and not a module of its own: `wiki_server.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in wiki_server.py's own globals, so every name here is the tool's, as it was when this stood in the file.

def selftest() -> int:
    results = []
    tmp = Path(tempfile.mkdtemp(prefix="wiki-server-")).resolve()
    try:
        wiki = tmp / "openwiki"
        wiki.mkdir()
        (wiki / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# toy\n')
        (wiki / "tide-gauge-drift.md").write_text("---\ntype: pitfall\nstatus: draft\n---\n\n# The harbour tide gauge drifts in summer\n\nIt reads high in warm months. See [the sensor](sensor.md).\n\n## What to do\n\nCompare changes.\n\n## Why\n\nNot known.\n")
        (wiki / "sensor.md").write_text("---\ntype: dataset\nstatus: stable\nverified: { by: human:toy-responsible-scientist, at: 2026-01-02T00:00:00Z }\n---\n\n# The harbour pressure sensor\n\nA pressure sensor on the harbour quay, beside the tide gauge.\n")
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
        results.append(("search says who signed a signed page", any(ln.startswith("sensor.md") and "signed by human:toy-responsible-scientist" in ln for ln in text(3).splitlines())))
        results.append(("search does not list files another tool manages", ".claims" not in text(3)))
        results.append(("read returns one section when asked for it", text(4).startswith("## What to do") and "Compare changes." in text(4) and "Not known" not in text(4)))
        results.append(("read returns a whole page, front matter included, so its own sign-off lines can be seen", "verified:" in text(7) and "pressure sensor" in text(7)))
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
                        len(mine) == 1 and len(theirs) == 1 and "signed by human:toy-responsible-scientist in the base openwiki" in mine[0]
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
        results.append(("A6-03: a factory whose own base is the repository's top is served nothing, and says why",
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
