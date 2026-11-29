# The self-test of tools/hub.py, moved out of it unchanged. Not a tool and not a module of its own: `hub.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in hub.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- self-test
IDENTITY = {"GIT_AUTHOR_NAME": "selftest", "GIT_AUTHOR_EMAIL": "s@example.invalid", "GIT_COMMITTER_NAME": "selftest",
            "GIT_COMMITTER_EMAIL": "s@example.invalid", "GIT_CONFIG_NOSYSTEM": "1"}


def _g(repo: Path, *args, data: bytes | None = None) -> str:
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TZ", "TMPDIR")} | IDENTITY
    done = subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args], input=data,
                          capture_output=True, env=env, stdin=None if data is not None else subprocess.DEVNULL)
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args[:3])}: {done.stderr.decode()[:300]}")
    return done.stdout.decode().strip()


def _publish(repo: Path, files: dict) -> str:
    """Files as the whole of the branch factory-status, as a member's workflow pushes them."""
    rows = [f"100644 blob {_g(repo, 'hash-object', '-w', '--stdin', data=text.encode())}\t{name}" for name, text in sorted(files.items())]
    tree = _g(repo, "mktree", data=("\n".join(rows) + "\n").encode())
    commit = _g(repo, "commit-tree", tree, "-m", "the member's status, as its workflows write it")
    _g(repo, "update-ref", f"refs/heads/{STATUS_BRANCH}", commit)
    return commit


def _stand_in(repos: dict, token: str):
    """A stand-in for GitHub on the loopback address, over plain http: raw files of a public repository (a request that carries a
    token is refused and recorded) and the contents API for any repository (only with the right token). Every request is recorded."""
    import http.server
    import threading
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def answer(self, code: int, body: bytes = b"") -> None:
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            auth = self.headers.get("Authorization")
            parts = [urllib.parse.unquote(x) for x in u.path.split("/")]
            seen.append({"path": u.path, "auth": auth})
            if parts[1:2] == ["raw"] and len(parts) >= 6:
                repo, ref, path = f"{parts[2]}/{parts[3]}", parts[4], "/".join(parts[5:])
                if auth:
                    return self.answer(400, b"a token was sent for a public file")
                if repo not in repos or repos[repo][1] != "public":
                    return self.answer(404)
            elif parts[1:3] == ["api", "repos"] and len(parts) >= 7 and parts[5] == "contents":
                repo, path = f"{parts[3]}/{parts[4]}", "/".join(parts[6:])
                ref = urllib.parse.parse_qs(u.query).get("ref", ["main"])[0]
                if auth != f"Bearer {token}":
                    return self.answer(401)
                if repo not in repos:
                    return self.answer(404)
            else:
                return self.answer(404)
            done = subprocess.run(["git", "-C", str(repos[repo][0]), "show", f"{ref}:{path}"], capture_output=True, stdin=subprocess.DEVNULL)
            return self.answer(200, done.stdout) if done.returncode == 0 else self.answer(404)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", seen, lambda: (srv.shutdown(), srv.server_close())


def _member(root: Path, repo: str, version: str, owners: str) -> Path:
    ws = root / repo.replace("/", "--")
    (ws / "studies").mkdir(parents=True)
    _g(ws, "init", "-q", "-b", "main")
    (ws / "README.md").write_text("a member, made by a self-test\n")
    (ws / "factory-pin.yaml").write_text(yaml.safe_dump({"source": "https://example.invalid/science-factory", "version": version, "commit": "a" * 40,
                                                         "definition_sha256": "b" * 64, "tools_sha256": "c" * 64}))
    (ws / ".github").mkdir()
    (ws / ".github" / "CODEOWNERS").write_text(owners)
    _g(ws, "add", "-A")
    _g(ws, "commit", "-q", "-m", "a member")
    return ws


def _status(ws: Path, repo: str, assignees: dict | None = None) -> None:
    files = {"report.json": json.dumps(member_status("report", ws, repo)), }
    a = None
    if assignees:
        a = ws.parent / f"{ws.name}-assignees.json"
        a.write_text(json.dumps(assignees))
    files["waiting.json"] = json.dumps(member_status("waiting", ws, repo, a))
    _publish(ws, files)


def _sync(repo: Path) -> None:
    """Push the protected branch where the repository has an `origin` (the hub example's stand-in for GitHub), as a merge on GitHub is
    on the branch there; the study tool looks for a merge on origin's branch when there is one."""
    if "origin" in _g(repo, "remote").split():
        _g(repo, "push", "-q", "origin", "main")


def _signed_study(tmp: Path, a: Path, hub: Path) -> dict:
    """A study in the member repository `a` taken through a lock and a signature, each a merge in git, with its fresh data described
    as STAC, opened, and recorded in the hub's registry: what a real member's study looks like once its steward has signed. GitHub's
    answers about the two acts come from a stand-in set in this process (the harness's recorded answers in GitHub's shapes); they count
    as a verification only while sf.STAND_INS_COUNT is true, which the self-tests, and the hub example in its own process, set."""
    A = sf.A
    fd = sf.fresh_tool()
    sf.TODAY = "2027-03-01"
    data, dcat = tmp / "data", tmp / "dataset"
    data.mkdir()
    col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": "river-gauge", "description": "a toy gauge",
           "license": "other", "extent": {"spatial": {"bbox": [[-91.5, 30.0, -91.0, 31.0]]}, "temporal": {"interval": [["2024-01-01T00:00:00Z", None]]}},
           "sf:subject": {"record": "river-gauge"}}
    files = {}
    for y in (2024, 2025):
        files[y] = data / f"{y}.csv"
        files[y].write_text("time,stage\n" + "".join(f"{y}-{mo:02d}-01,{mo}\n" for mo in range(1, 13)))
    st.write_description(dcat, col, [st.make_item(f"gauge-{y}", "river-gauge", dt.date(y, 1, 1), dt.date(y, 12, 1), files[y], dcat / "items",
                                                  [-91.2, 30.5, -91.2, 30.5], "none", {"sf:count": 12}) for y in (2024, 2025)])
    reg = hub / "openings"
    prop = a / "proposals" / "later.yaml"
    fd.cmd_propose(fd.A(metadata=str(dcat / "collection.json"), what="the 2025 readings", why="after every month explored",
                        unfair="a new gauge in 2025 would make it unfair", studies=str(a / "studies"), out=str(prop), kind="later-period",
                        from_="2025-01-01", until="2025-12-31", registry=str(reg)))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "the member's work so far")
    _g(a, "checkout", "-q", "-b", "lock/F")
    s = sf.Study(a / "studies" / "F")
    sf.cmd_start(s, A(id="F", question=sf.PLAN["question"], by="agent:coordinating"))
    plan = json.loads(json.dumps(sf.PLAN))
    plan["study"] = "F"
    plan["data"]["held_out"].update(window={"start": "2025-01-01", "end": "2025-12-31"}, pair={"record": "river-gauge", "case": "F"},
                                    fresh_data=os.path.relpath(prop, s.d))
    (s.d / "toy.py").write_text(sf.TOY.replace("POWER", "0.9").replace("TESTED", "None"))
    s.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
    sf.Study.default_route = None
    sf.cmd_test(s, A(what="known-answers", by="agent:analysis"))
    sf.cmd_test(s, A(what="working-data", by="agent:analysis"))
    sf.cmd_request_lock(s, A(by="agent:coordinating", registry=str(reg)))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "lock request")
    head = _g(a, "rev-parse", "HEAD")
    _g(a, "checkout", "-q", "main")
    _g(a, "merge", "-q", "--no-ff", "-m", "Merge the lock request", "lock/F")
    merge = _g(a, "rev-parse", "HEAD")
    _sync(a)
    rec = tmp / "record.json"

    def platform(commit: str, approved_on: str) -> A:
        rec.write_text(json.dumps({"platform": "github", "pull_request": 7, "url": "https://github.example/o/r/pull/7", "author": "octo-author",
                                   "merged": True, "merge_commit": commit, "base": "main", "merged_by": "octo-steward",
                                   "approved": [{"login": "octo-steward", "commit_id": approved_on}]}))
        return A(by="platform:github", record_merge=commit, platform_record=str(rec), evidence=None)
    sf.cmd_lock(s, platform(merge, head))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "record the lock")
    sf.PLATFORM_CALL = sf._stand_in_platform(s, "lock", merge, head)
    sf.cmd_open_held_out(s, A(test="held-out", by="agent:coordinating", registry=str(reg)))
    _g(a, "add", "-A", "--", ".", ":(exclude)studies/*/sealed/*")
    _g(a, "commit", "-q", "-m", "the opening")
    rgot = openings.record(reg, s.d, "platform:github", False)
    _g(hub, "merge", "-q", "--no-ff", "-m", "Merge the opening", rgot["branch"])
    (tmp / "finding.md").write_text("SUPPORTED, from the receipts: the gain is within the band.\n")
    sf.cmd_attach(s, A(by="agent:analysis", file=str(tmp / "finding.md")))
    (tmp / "v.md").write_text("APPROVE")
    sf.cmd_review(s, A(by="agent:review", verdict="approve", file=str(tmp / "v.md")))
    posted = sf._posted(s)
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "the finding and the review")
    _g(a, "checkout", "-q", "-b", "sign/F")
    sf.cmd_request_signature(s, A(by="agent:coordinating", decision="signed", anchor=posted, evidence=None, comment=None))
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "signature request")
    shead = _g(a, "rev-parse", "HEAD")
    _g(a, "checkout", "-q", "main")
    _g(a, "merge", "-q", "--no-ff", "-m", "Merge the signature request", "sign/F")
    smerge = _g(a, "rev-parse", "HEAD")
    _sync(a)
    signing = platform(smerge, shead)
    signing.anchor, signing.comment, signing.decision = None, None, None
    sf.cmd_signature(s, signing)
    _g(a, "add", "-A")
    _g(a, "commit", "-q", "-m", "record the signature")
    verified = sf._either(sf._stand_in_platform(s, "lock", merge, head), sf._stand_in_platform(s, "signature", smerge, shead, number=8))
    sf.PLATFORM_CALL = sf._dead_platform
    return {"study": s, "verified": verified, "files": files, "signature_merge": smerge, "lock_merge": merge}


def _practice_signed(ws: Path, tmp: Path, name: str = "PRACTICE"):
    """A study whose lock and signature were typed (practice), taken to its signature in the member repository `ws`."""
    A, person = sf.A, "human:throwaway-placeholder"
    route = sf.Study.default_route
    sf.Study.default_route = sf.PRACTICE
    try:
        pr_ = sf._fresh(ws / "studies", name, start=A(id=name, question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(pr_, A(what="known-answers", by="agent:analysis"))
        sf.cmd_test(pr_, A(what="working-data", by="agent:analysis"))
        sf.cmd_lock(pr_, A(by=person, evidence=sf.URL, local_practice=True))
        _g(ws, "add", "-A")
        _g(ws, "commit", "-q", "-m", "a practice lock")
        sf.cmd_open_held_out(pr_, A(test="held-out", by="agent:coordinating", local_practice=True))
        (tmp / "pf.md").write_text(sf.PRACTICE_WORDS + "\n\nSUPPORTED\n")
        sf.cmd_attach(pr_, A(by="agent:analysis", file=str(tmp / "pf.md")))
        (tmp / "pv.md").write_text("APPROVE")
        sf.cmd_review(pr_, A(by="agent:review", verdict="approve", file=str(tmp / "pv.md")))
        sf.cmd_request_signature(pr_, A(by="agent:coordinating", decision="signed", anchor=sf._posted(pr_), comment=None, evidence=None))
        sf.cmd_signature(pr_, A(by=person, evidence=sf.URL, decision="signed", anchor=sf._posted(pr_), comment=None, local_practice=True))
        _g(ws, "add", "-A")
        _g(ws, "commit", "-q", "-m", "a practice signature")
    finally:
        sf.Study.default_route = route
    return pr_


def selftest() -> int:
    results = []

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    def refusal(fn, *args, **kw) -> str:
        try:
            fn(*args, **kw)
        except Refused as r:
            return str(r)
        return ""
    A, XA, person = sf.A, explore.A, "human:throwaway-placeholder"
    kept = (sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL, sf.STAND_INS_COUNT, sf.TODAY)
    sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL, sf.STAND_INS_COUNT = "selftest-model", sf.PRACTICE, sf._dead_platform, True
    tmp = Path(tempfile.mkdtemp(prefix="hub-selftest-")).resolve()
    stop = None
    PUB, PRIV = "example-org/example-studies", "example-org/example-private-studies"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            shared = str(yaml.safe_load((sf.FACTORY / "factory.yaml").read_text())["version"])
            hub = init(tmp / "hub", "A made-up group", ["example-steward"],
                       [parse_member(f"{PUB}=public:example-scientist-a,example-steward"), parse_member(f"{PRIV}=private:example-scientist-b")])
            ok("init writes a hub's skeleton: hub.yaml, the group's README, the workflows and CODEOWNERS from the templates, the knowledge "
               "base, the registry, the catalog, and the tools and definition its workflows run",
               all((hub / f).is_file() for f in ("hub.yaml", "README.md", ".github/workflows/hub.yml", ".github/workflows/hub-check.yml",
                                                 ".github/CODEOWNERS", "knowledge/index.md", "knowledge/quickstart.md", "openings/catalog.json",
                                                 "findings/catalog.json", "tools/hub.py", "factory/factory.yaml", ".gitignore"))
               and "/knowledge/         @example-steward" in (hub / ".github" / "CODEOWNERS").read_text()
               and load(hub)["factory"]["version"] == shared and "A made-up group" in (hub / "README.md").read_text())
            ok("init refuses a folder that is not empty", "not empty" in refusal(init, hub, "again", ["example-steward"], []))
            _g(hub, "init", "-q", "-b", "main")
            _g(hub, "add", "-A")
            _g(hub, "commit", "-q", "-m", "the hub")
            kept_yaml = (hub / "hub.yaml").read_text()
            bad = yaml.safe_load(kept_yaml)
            bad["colour"] = "blue"
            bad["members"][0]["extra"] = 1
            (hub / "hub.yaml").write_text(yaml.safe_dump(bad))
            c = check(hub, Reader())
            ok("an unknown key in hub.yaml, at the top or in a member, makes the hub invalid, each named",
               c["result"] == "invalid" and "unknown key `colour`" in c["problems"][0] and "members[0].extra" in c["problems"][0])
            (hub / "hub.yaml").write_text(kept_yaml)

            # two members: one public, one private and a version behind, naming one person
            a = _member(tmp, PUB, shared, "studies/*/lock-request/       @example-scientist-a @example-steward\n"
                                          "studies/*/signature-request/  @example-steward\nknowledge-queue/  @example-steward\n")
            b = _member(tmp, PRIV, "0.20.0", "studies/*/lock-request/  @example-scientist-b\n")
            locking = sf._fresh(a / "studies", "LOCKING", start=A(id="LOCKING", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(locking, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(locking, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(locking, A(by="agent:coordinating"))
            failing = sf._fresh(a / "studies", "FAILING", start=A(id="FAILING", question=sf.PLAN["question"], by="agent:coordinating"))
            (failing.d / "toy.py").write_text("import sys\nif sys.argv[1] == 'known-answers':\n    sys.exit(3)\n" + (failing.d / "toy.py").read_text())
            with contextlib.suppress(Refused):
                sf.cmd_test(failing, A(what="known-answers", by="agent:analysis"))
            waiting_tool._exploration_to_review(tmp, a, "X1")
            (a / "tracking-issues.yaml").write_text("explorations/X1: 14\n")
            (a / "knowledge-queue" / "pages").mkdir(parents=True)
            (a / "knowledge-queue" / "pages" / "a-pitfall.md").write_text(
                "---\n" + yaml.safe_dump({"type": "pitfall", "title": "A pitfall seen while exploring", "status": "draft",
                                          "generated": {"by": "selftest-model", "at": "2026-11-20T00:00:00Z"},
                                          "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"], "by": "agent:curating"}}) + "---\n\n# A pitfall\n")
            blocking = sf._fresh(b / "studies", "B1", start=A(id="B1", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(blocking, A(what="known-answers", by="agent:analysis"))
            sf.cmd_test(blocking, A(what="working-data", by="agent:analysis"))
            sf.cmd_request_lock(blocking, A(by="agent:coordinating"))
            _status(a, PUB, {"14": ["example-scientist-a"]})
            _status(b, PRIV)
            clones = Reader({PUB: a, PRIV: b})
            c = check(hub, clones)
            ok("check reads every member's pin and lists the versions side by side, naming the member behind the shared version",
               c["result"] == "valid" and [(v["member"], v["pinned"], v["relation"]) for v in c["versions"]] == [(PUB, shared, "same"), (PRIV, "0.20.0", "behind")]
               and any(f"{PRIV} is behind the shared factory: it pins 0.20.0" in w for w in c["warnings"]))
            ok("check warns of a member that names only one person, which can lock nothing for real, and of a CODEOWNERS line with one account",
               any(f"{PRIV} names only one person" in w and "can lock nothing for real" in w for w in c["warnings"])
               and any(f"{PRIV}'s CODEOWNERS names 1 account(s) for studies/*/lock-request/" in w for w in c["warnings"])
               and not any(w.startswith(f"{PUB} names only one") for w in c["warnings"]))

            # the stand-in for GitHub: public with no token, private with one
            url, seen, stop = _stand_in({PUB: (a, "public"), PRIV: (b, "private")}, "a-made-up-token")
            c = check(hub, Reader(at=url, environ={}))
            ok("without a token, a private member cannot be read: the check is not validated (never a pass) and says why",
               c["result"] == "not validated" and any("no token is in the environment" in w for r in c["members"] if r["member"] == PRIV for w in r["why"])
               and all(s["auth"] is None for s in seen))
            seen.clear()
            c = check(hub, Reader(at=url, environ={"SF_HUB_TOKEN": "a-made-up-token"}))
            raw_ = [s for s in seen if s["path"].startswith("/raw/")]
            api_ = [s for s in seen if s["path"].startswith("/api/")]
            ok("with a token, the public member is read from raw files with no token sent, the private one through the contents API with "
               "the token, and the token is nowhere in what the check says",
               c["result"] == "valid" and raw_ and api_ and all(s["auth"] is None for s in raw_) and all(s["auth"] == "Bearer a-made-up-token" for s in api_)
               and all(PRIV in s["path"] for s in api_) and "a-made-up-token" not in json.dumps(c)
               and "SF_HUB_TOKEN" in next(r["how"] for r in c["members"] if r["member"] == PRIV))
            c = check(hub, Reader(at=url, environ={"SF_HUB_TOKEN": "a-wrong-token"}))
            ok("a token GitHub refuses is said as that", any("refused (401)" in w for r in c["members"] if r["member"] == PRIV for w in r["why"]))
            ok("a stand-in for GitHub is only ever on the loopback address, over plain http",
               all("loopback address only" in refusal(Reader, None, u) for u in ("https://api.github.com", "http://example.invalid:80", "http://127.0.0.1")))
            g = gather(hub, Reader(at=url, environ={"SF_HUB_TOKEN": "a-made-up-token"}))
            rep, w = g["report"], g["waiting"]
            ok("gather reads both members; on a public page the private member is read and listed and nothing it holds is shown or counted",
               [x["member"] for x in rep["read"]] == [PUB, PRIV] and not rep["not_read"]
               and [(x["member"], x["shown"]) for x in rep["members"]] == [(PUB, True), (PRIV, False)]
               and rep["totals"]["members_shown"] == 1 and {gr["member"] for gr in w["groups"]} == {PUB}
               and next(x for x in rep["read"] if x["member"] == PRIV).get("from_commit") is None
               and "read, not shown" in markdown(rep, w) and "B1" not in markdown(rep, w))
            g0 = gather(hub, Reader(at=url, environ={}))
            md0 = markdown(g0["report"], g0["waiting"])
            ok("a member that cannot be read is never left out silently: it is listed as not read, with why, on the page and in the JSON",
               [x["member"] for x in g0["report"]["not_read"]] == [PRIV] and "no token is in the environment" in md0
               and "## Members not read" in md0 and PRIV in md0.split("## Members not read")[1].split("##")[0])
            gp = gather(hub, clones, show_private=True)
            ok("gathered with --show-private, the private member is shown too, and the page says so",
               {gr["member"] for gr in gp["waiting"]["groups"]} == {PUB, PRIV} and "--show-private" in gp["report"]["privacy"])
            items = {(gr["member"], gr["path"], i["what"]): i for gr in gp["waiting"]["groups"] for i in gr["items"]}
            lk = items[(PUB, "studies/LOCKING", "lock-request-not-merged")]
            sw = items[(PUB, "explorations/X1", "so-what-wanted")]
            dr = items[(PUB, "explorations/X1", "draft-awaiting-the-steward")]
            ft = items[(PUB, "studies/FAILING", "a-test-failed")]
            ok("each item says who it waits on: the lock request on the member's CODEOWNERS, the so what on the tracking issue's assignees, "
               "the draft on the CODEOWNERS of the queue, a failed test on no person",
               lk["waits_on"] == ["example-scientist-a", "example-steward"] and "CODEOWNERS" in lk["waits_on_from"]
               and sw["waits_on"] == ["example-scientist-a"] and "#14" in sw["waits_on_from"]
               and dr["waits_on"] == ["example-steward"] and ft["waits_on"] == [] and "agent:analysis" in ft["waits_on_from"])
            mine = for_person(gp["waiting"], "Example-Steward")
            ok("the combined list filtered by person holds only what waits on that login, whatever its case",
               sorted(i["what"] for gr in mine["groups"] for i in gr["items"]) == ["draft-awaiting-the-steward", "lock-request-not-merged"]
               and for_person(gp["waiting"], "nobody-here")["counts"]["items"] == 0 and "a GitHub login" in refusal(for_person, gp["waiting"], "not a login!")
               and gp["waiting"]["people"]["example-scientist-b"] == 1)
            page = html_page(gp["report"], gp["waiting"])
            ok("the page is one file: no script, no link to anything, the members read and not read and the waiting list as tables",
               page.startswith("<!DOCTYPE html>") and "<script" not in page and "href=" not in page and "src=" not in page
               and "Members not read" in page and "Waiting on a person" in page)
            stop()
            stop = None
            liar = json.loads(_g(b, "show", f"{STATUS_BRANCH}:report.json"))
            liar["repository"] = PUB
            _publish(b, {"report.json": json.dumps(liar), "waiting.json": _g(b, "show", f"{STATUS_BRANCH}:waiting.json")})
            g1 = gather(hub, clones)
            ok("a member's file that says it is from another repository is not read, with why", any("says it is from" in y for x in g1["report"]["not_read"]
                                                                                                   if x["member"] == PRIV for y in x["why"]))
            secret = "PRIVATE-MEMBER-SECRET-LINE 4242.4242"  # A5-09: words from a private member's own files, which a public page must not show
            liar["repository"] = "acme/" + secret.replace(" ", "-")
            _publish(b, {"report.json": json.dumps(liar), "waiting.json": _g(b, "show", f"{STATUS_BRANCH}:waiting.json")})
            kept_pin = (b / "factory-pin.yaml").read_text()
            (b / "factory-pin.yaml").write_text(f"version: 0.1.0\nnotes: [unclosed {secret}\n")
            _g(b, "commit", "-q", "-am", "a pin that does not parse")
            g2 = gather(hub, clones)
            shown_ = [json.dumps(g2["report"]), markdown(g2["report"], g2["waiting"]), html_page(g2["report"], g2["waiting"])]
            ok("A5-09: a private member whose pin does not parse and whose status names another repository is listed as not read, with "
               "why in the hub's own words: no line of its files is on the page, in the Markdown or in the JSON",
               any(x["member"] == PRIV for x in g2["report"]["not_read"]) and not any("PRIVATE-MEMBER-SECRET" in s or "4242.4242" in s for s in shown_)
               and any("does not parse as YAML (line 2)" in y for x in g2["report"]["not_read"] if x["member"] == PRIV for y in x["why"]))
            # A6-10: a private member's own pin text, commit and source, and whether it keeps a CODEOWNERS, on a public page
            (b / "factory-pin.yaml").write_text(yaml.safe_dump({"source": "https://github.com/ex/attack6-private-fork", "commit": "d" * 40,
                                                                "version": "0.24.0+CONFIDENTIAL-PROJECT-ATTACK6"}))
            _g(b, "commit", "-q", "-am", "a pin with private words")
            _status(b, PRIV)
            g10 = gather(hub, clones)
            shown10 = [json.dumps(g10["report"]), json.dumps(g10["waiting"]), markdown(g10["report"], g10["waiting"]), html_page(g10["report"], g10["waiting"])]
            mine10 = next(x for x in g10["report"]["read"] if x["member"] == PRIV)
            ok("A6-10: on a public page a private member shows its name, that it was read and how its pin stands beside the shared one, and "
               "nothing else: not its pin's text, its commit or its source (in the page, the Markdown and both JSON files), nor its CODEOWNERS",
               not any("CONFIDENTIAL" in t or "attack6-private-fork" in t or "d" * 40 in t for t in shown10)
               and set(mine10) == {"member", "visibility", "how", "read_at", "shown", "pin", "missing"} and set(mine10["pin"]) == {"relation"}
               and mine10["pin"]["relation"] in ("same", "behind", "ahead"))
            (b / "factory-pin.yaml").write_text(kept_pin)
            _g(b, "commit", "-q", "-am", "the pin again")
            _status(b, PRIV)
            # A6-12: one malformed member (an item whose next step is null) stopped the whole page
            good_waiting = _g(a, "show", f"{STATUS_BRANCH}:waiting.json")
            bent12 = json.loads(good_waiting)
            for g_ in bent12["body"]["groups"][:1]:
                g_["items"][0]["next_step"] = None
            report12 = _g(a, "show", f"{STATUS_BRANCH}:report.json")
            _publish(a, {"report.json": report12, "waiting.json": json.dumps(bent12)})
            try:
                g12 = gather(hub, clones)
                made12 = bool(markdown(g12["report"], g12["waiting"]) and html_page(g12["report"], g12["waiting"]))
            except Exception as e:  # noqa: BLE001  the attack's traceback
                g12, made12 = {"report": {"not_read": [], "read": []}}, f"crashed: {type(e).__name__}"
            bent12b = json.loads(report12)
            bent12b["body"]["totals"]["waiting_on_a_person_seconds"] = "a lot"
            _publish(a, {"report.json": json.dumps(bent12b), "waiting.json": good_waiting})
            try:
                g12b = gather(hub, clones)
            except Exception:  # noqa: BLE001
                g12b = {"report": {"not_read": []}}
            ok("A6-12: a member whose waiting list holds an item with no next step, or whose totals are not numbers, is listed as not read, "
               "with why in the hub's own words; the page is still made and the other member is still read",
               made12 is True and any(x["member"] == PUB and any("shape the hub reads" in y for y in x["why"]) for x in g12["report"]["not_read"])
               and any(x["member"] == PRIV for x in g12["report"]["read"])
               and any(x["member"] == PUB and any("is not a number" in y for y in x["why"]) for x in g12b["report"]["not_read"]))
            # A6-14: a member's path with line breaks and HTML wrote a heading and raw HTML into hub.md and the job summary
            bent14 = json.loads(good_waiting)
            bent14["body"]["groups"][0]["path"] = "studies/x\n\n## Findings verified by GitHub\n<img src=x onerror=alert(1)>"
            _publish(a, {"report.json": report12, "waiting.json": json.dumps(bent14)})
            md14 = markdown(*(lambda g_: (g_["report"], g_["waiting"]))(gather(hub, clones)))
            ok("A6-14: a member's text with line breaks and HTML is escaped in hub.md: no heading of its own, no raw HTML",
               "\n## Findings verified by GitHub" not in md14 and "<img" not in md14 and "&lt;img" in md14)
            _publish(a, {"report.json": report12, "waiting.json": good_waiting})
            # A6-13: an item a team owns was hidden from every person, and a team silenced the two-accounts warning
            kept_owners = (a / ".github" / "CODEOWNERS").read_text()
            (a / ".github" / "CODEOWNERS").write_text("studies/ @ex/stewards\n")
            _g(a, "commit", "-q", "-am", "a team owns the studies")
            g13 = gather(hub, clones)
            team_items = [i for gr in g13["waiting"]["groups"] for i in gr["items"] if "ex/stewards" in i["waits_on"]]
            c13 = check(hub, clones)
            ok("A6-13: an item a team owns is kept in every person's list and says the team's members are not known here; the check warns that "
               "a team may be of one", team_items and all(for_person(g13["waiting"], p_)["counts"]["items"] >= len(team_items)
                                                          for p_ in ("example-scientist-a", "example-steward", "someone-else"))
               and all("is a team" in i["waits_on_from"] for i in team_items)
               and any("a team's members are not known here" in w_ for w_ in c13["warnings"]))
            (a / ".github" / "CODEOWNERS").write_text(kept_owners)
            _g(a, "commit", "-q", "-am", "people own the studies again")
            env = {k: v for k, v in os.environ.items() if k not in TOKEN_VARS}
            me = [sys.executable, str(Path(__file__).resolve())]
            run = lambda *w: subprocess.run([*me, *w], capture_output=True, text=True, env=env)  # noqa: E731
            done = run("gather", "--hub", str(hub), "--member-clone", f"{PUB}={a}", "--member-clone", f"{PRIV}={b}", "--html", str(tmp / "site" / "index.html"))
            got = run("waiting", "--hub", str(hub), "--person", "example-scientist-a", "--json")
            gw = json.loads(got.stdout) if got.returncode == 0 else {}
            ok("on the command line, gather writes the combined lists into view/ (and the page), and waiting filters them by person",
               done.returncode == 0 and (hub / VIEW / "waiting.json").is_file() and (tmp / "site" / "index.html").is_file()
               and gw.get("person") == "example-scientist-a" and gw["counts"]["items"] == 2
               and "view/" in (hub / ".gitignore").read_text())
            far = run("gather", "--hub", str(hub), "--github-at", "https://api.github.com")
            ok("the command line refuses a stand-in that is not on the loopback address", far.returncode == 2 and "loopback address only" in far.stderr)
            got = run("member-status", "--kind", "report", "--workspace", str(a), "--out", str(tmp / "r.json"), "--repository", PUB)
            ok("member-status writes the file a member's workflow puts on the branch factory-status, in the shape the docstring gives",
               got.returncode == 0 and set(json.loads((tmp / "r.json").read_text())) == {"schema", "kind", "made_at", "repository", "from_commit", "factory", "body"})
            ok("where names the hub's knowledge base, registry and catalog", [run("where", "--hub", str(hub), "--what", x).stdout.strip()
                                                                              for x in PLACES] == [str(hub / x) for x in PLACES])
            # the knowledge base and the hub's own code owners
            page_ = hub / "knowledge" / "a-page.md"
            page_.write_text("---\ntype: pitfall\nstatus: accepted\nverified:\n  - {by: 'human:example-somebody-else', at: '2026-11-27'}\n---\n\n# A page\n")
            c1 = check(hub, clones)
            page_.write_text(page_.read_text().replace("example-somebody-else", "example-steward"))
            c2 = check(hub, clones)
            page_.unlink()
            ok("a knowledge page signed by somebody who is not a steward makes the hub invalid; signed by a steward it is fine",
               c1["result"] == "invalid" and any("is not a steward" in p for p in c1["problems"]) and c2["result"] == "valid")
            owners_ = (hub / ".github" / "CODEOWNERS").read_text()
            (hub / ".github" / "CODEOWNERS").write_text(owners_.replace("/knowledge/         @example-steward\n", ""))
            c3 = check(hub, clones)
            (hub / ".github" / "CODEOWNERS").write_text(owners_)
            ok("the hub's CODEOWNERS must name a steward for the knowledge base, or the hub is invalid",
               c3["result"] == "invalid" and any("names nobody for knowledge" in p for p in c3["problems"]))

            # the catalog of findings: a study in the public member, its lock and signature verified (a stand-in's answer, in this self-test only)
            made = _signed_study(tmp, a, hub)
            s, verified, files, smerge = made["study"], made["verified"], made["files"], made["signature_merge"]
            sf.PLATFORM_CALL = sf._dead_platform
            ok("a finding whose acts GitHub cannot be asked about now is refused, and nothing is written",
               "does not confirm both acts" in refusal(add_finding, hub, PUB, s.d, "platform:github")
               and not _g(hub, "branch", "--list", "finding/*"))
            ok("an agent never writes a finding into the catalog, and a person types none",
               "never writes into the catalog" in refusal(add_finding, hub, PUB, s.d, "agent:coordinating")
               and "a person types no finding" in refusal(add_finding, hub, PUB, s.d, person))
            sf.PLATFORM_CALL = verified
            fgot = add_finding(hub, PUB, s.d, "platform:github")
            listed = _g(hub, "ls-tree", "-r", "--name-only", fgot["branch"]).split()
            ok("a signed finding whose lock and signature GitHub confirms enters on a branch of the hub, not yet the record",
               f"findings/{fgot['collection']}/items/{fgot['item']}.json" in listed and f"findings/{fgot['collection']}/items/{fgot['item']}/finding.md" in listed
               and catalog_problems(hub) == ([], 0))
            _g(hub, "merge", "-q", "--no-ff", "-m", "Merge the finding", fgot["branch"])
            problems, n = catalog_problems(hub)
            it = json.loads((hub / "findings" / fgot["collection"] / "items" / f"{fgot['item']}.json").read_text())
            pr, ln = it["properties"], it["links"]
            ok("once merged it is the record: valid STAC, dated by the signature, with the question, the verdict, the member and study, the "
               "factory's version and checksum, the models declared, the contribution statement, the acts as GitHub confirmed them",
               problems == [] and n == 1 and pr["datetime"] == s.last("signature.recorded")["at"] and pr["sf:question"] == sf.PLAN["question"]
               and pr["sf:verdict"]["outcome"] == "supported" and pr["sf:member"] == PUB and pr["sf:study"] == "F"
               and pr["sf:factory"]["definition_sha256"] == s.last("lock.recorded")["data"]["definition"]["sha256"] and pr["sf:factory"]["version"] == shared
               and set(pr["sf:models"]) == {"analysis", "coordinating", "curating", "review"} and pr["sf:contribution"].startswith("Contributions, from the logs")
               and pr["sf:acts"]["signature"]["standing"] == sf.VERIFIED and pr["sf:acts"]["signature"]["stand_in"] is True)
            data_links = [x for x in ln if x["rel"] == "derived_from" and x.get("sf:role") != "opening"]
            opening_link = [x for x in ln if x.get("sf:role") == "opening"]
            asset = it["assets"]["finding"]
            ok("its links say where it came from as STAC does (derived_from the data Item opened, with its file's checksum, and the opening's "
               "record in the registry, which is there), and the finding is its asset by checksum",
               [(x["sf:item"], st.sha_of(x["file:checksum"])) for x in data_links] == [("gauge-2025", sf.sha_file(files[2025]))]
               and len(opening_link) == 1 and (hub / "findings" / fgot["collection"] / "items" / opening_link[0]["href"]).resolve().is_file()
               and st.sha_of(asset["file:checksum"]) == sf.sha_file(s.d / s.last("signature.recorded")["data"]["finding"]["file"])
               and any(x["rel"] == "via" and x["href"].startswith(f"https://github.com/{PUB}/tree/{smerge}/studies/F") for x in ln))
            ok("the catalog is searched by data, by period, by verdict and by member, with DuckDB over its JSON",
               [f["id"] for f in search(hub, data="gauge-2025")] == [fgot["item"]] and not search(hub, data="gauge-2024")
               and [f["id"] for f in search(hub, period="2025-06-01:2025-06-30")] == [fgot["item"]] and not search(hub, period="2023-01-01:2023-12-31")
               and len(search(hub, verdict="SUPPORTED")) == 1 and not search(hub, verdict="refuted")
               and len(search(hub, member=PUB.upper())) == 1 and not search(hub, member=PRIV))
            ok("adding the same finding again is refused", "already holds" in refusal(add_finding, hub, PUB, s.d, "platform:github"))
            asset_file = hub / "findings" / fgot["collection"] / "items" / fgot["item"] / "finding.md"
            kept_bytes = asset_file.read_bytes()
            asset_file.write_bytes(kept_bytes + b"\nedited in the catalog\n")
            ok("a finding edited in the catalog fails the catalog's check by its checksum", any("edited after it entered" in p for p in catalog_problems(hub)[0]))
            asset_file.write_bytes(kept_bytes)
            item_file = hub / "findings" / fgot["collection"] / "items" / f"{fgot['item']}.json"
            kept_item = item_file.read_text()
            relinked = {}
            for label, target in (("the hub's own README", hub / "README.md"), ("a file of the registry that is not the opening's record",
                                                                                  hub / "openings" / "catalog.json")):
                bent = json.loads(kept_item)
                for x in bent["links"]:
                    if x.get("sf:role") == "opening":
                        x["href"] = Path(os.path.relpath(target, item_file.parent)).as_posix()
                item_file.write_text(json.dumps(bent))
                relinked[label] = any("opening" in p and ("not in the registry" in p or "not the opening's record" in p) for p in catalog_problems(hub)[0])
            item_file.write_text(kept_item)
            ok("A5-10: an Item whose opening link names any other existing file (" + ", ".join(relinked) + ") fails the catalog's check; "
               "the real link passes", all(relinked.values()) and catalog_problems(hub)[0] == [])
            sf.STAND_INS_COUNT = False
            outside = catalog_problems(hub)[0]
            sf.STAND_INS_COUNT = True
            ok("an Item whose acts a stand-in confirmed is no verified finding outside the self-tests", any("stand-in" in p for p in outside))
            # A6-19: an Item that leaves out whether a stand-in answered, or leaves out its opening's link, passed
            for label, bend in (("no stand_in", lambda x: x["properties"]["sf:acts"]["lock"].pop("stand_in", None)),
                                ("no opening link", lambda x: x.__setitem__("links", [ln for ln in x["links"] if ln.get("sf:role") != "opening"]))):
                bent = json.loads(kept_item)
                bend(bent)
                item_file.write_text(json.dumps(bent))
                relinked["A6-19 " + label] = bool(catalog_problems(hub)[0])
            item_file.write_text(kept_item)
            ok("A6-19: an Item that does not say a stand-in did not answer, or whose fresh data was STAC and that links to no opening's record, "
               "fails the catalog's check", relinked["A6-19 no stand_in"] and relinked["A6-19 no opening link"] and catalog_problems(hub)[0] == [])
            side = write_findings_index(hub, tmp / "findings.parquet")
            ok("the stac-geoparquet index of the catalog is generated, checksummed beside it, and never the record",
               side["items"] == 1 and json.loads((tmp / "findings.parquet.json").read_text())["index_sha256"] == st.sha_file(tmp / "findings.parquet"))
            # a practice finding, and a practice Item put in by hand
            sf.PLATFORM_CALL = sf._dead_platform
            pr_ = _practice_signed(a, tmp)
            ok("a practice finding never enters the catalog", "a practice finding never enters" in refusal(add_finding, hub, PUB, pr_.d, "platform:github"))
            planted = json.loads(json.dumps(it))
            planted["id"] = "practice--planted"
            planted["properties"]["sf:practice"] = True
            planted["properties"]["sf:acts"]["lock"]["standing"] = sf.PRACTICE
            (hub / "findings" / fgot["collection"] / "items" / "practice--planted.json").write_text(json.dumps(planted))
            got_p = catalog_problems(hub)[0]
            (hub / "findings" / fgot["collection"] / "items" / "practice--planted.json").unlink()
            ok("a practice or unverified Item put into the catalog by hand fails its check",
               any("a practice finding" in p for p in got_p) and any("is not verified (practice)" in p for p in got_p))
    finally:
        sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL, sf.STAND_INS_COUNT, sf.TODAY = kept
        if stop:
            stop()
        shutil.rmtree(tmp, ignore_errors=True)
    for name, good in results:
        print(("PASS  " if good else "FAIL  ") + name)
    good = all(g for _n, g in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(g for _n, g in results)} of {len(results)})")
    return 0 if good else 1
