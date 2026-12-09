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
            hub = init(tmp / "hub", "A made-up group", ["example-responsible-scientist"],
                       [parse_member(f"{PUB}=public:example-scientist-a,example-responsible-scientist"), parse_member(f"{PRIV}=private:example-scientist-b")])
            ok("init writes a hub's skeleton: hub.yaml, the group's README, the workflows and CODEOWNERS from the templates, the knowledge "
               "base, and the tools and factory its workflows run",
               all((hub / f).is_file() for f in ("hub.yaml", "README.md", ".github/workflows/hub.yml", ".github/workflows/hub-check.yml",
                                                 ".github/CODEOWNERS", "knowledge/index.md", "knowledge/quickstart.md",
                                                 "tools/hub.py", "factory/factory.yaml", ".gitignore"))
               and "/knowledge/         @example-responsible-scientist" in (hub / ".github" / "CODEOWNERS").read_text()
               and not (hub / "unblindings").exists() and not (hub / "findings").exists() and load(hub)["factory"]["version"] == shared and "A made-up group" in (hub / "README.md").read_text())
            ok("init refuses a folder that is not empty", "not empty" in refusal(init, hub, "again", ["example-responsible-scientist"], []))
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
            good = yaml.safe_load(kept_yaml)
            good["settings"] = {"outputs": {"paper_draft": {"venue": "agu"}}, "fixed": ["outputs.paper_draft.venue"]}
            fine = manifest_problems(good)
            good["settings"] = {"outputs": {"paper_draft": {"venu": "agu"}}, "criteria": {"power_to_refute_when_false": 0.5}}
            wrong = manifest_problems(good)
            ok("0.52 hub.yaml's `settings` is the group's layer of the settings: a group that fixes its venue is valid, and an unknown key "
               "(with the nearest known one) or a usual criterion looser than the factory's floor is refused",
               fine == [] and any("`outputs.paper_draft.venu` is not a setting; did you mean `outputs.paper_draft.venue`?" in q for q in wrong)
               and any("`criteria.power_to_refute_when_false` is at least 0.8" in q for q in wrong))
            ok("0.52 a hub's .gitignore leaves out the personal layer of the settings (factory/settings.local.yaml)",
               "factory/settings.local.yaml" in (hub / ".gitignore").read_text().splitlines())
            (hub / "hub.yaml").write_text(kept_yaml)

            # two members: one public, one private and a version behind, naming one person
            a = _member(tmp, PUB, shared, "studies/*/registration-request/       @example-scientist-a @example-responsible-scientist\n"
                                          "studies/*/sign-off-request/  @example-responsible-scientist\nknowledge-queue/  @example-responsible-scientist\n")
            b = _member(tmp, PRIV, "0.20.0", "studies/*/registration-request/  @example-scientist-b\n")
            registering = sf._fresh(a / "studies", "REGISTERING", start=A(id="REGISTERING", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(registering, A(what="simulation-study", by="agent:analyst"))
            sf.cmd_test(registering, A(what="working-data", by="agent:analyst"))
            sf.cmd_request_registration(registering, A(by="agent:coordinating"))
            failing = sf._fresh(a / "studies", "FAILING", start=A(id="FAILING", question=sf.PLAN["question"], by="agent:coordinating"))
            (failing.d / "toy.py").write_text("import sys\nif sys.argv[1] == 'simulation-study':\n    sys.exit(3)\n" + (failing.d / "toy.py").read_text())
            with contextlib.suppress(Refused):
                sf.cmd_test(failing, A(what="simulation-study", by="agent:analyst"))
            waiting_tool._exploration_to_review(tmp, a, "X1")
            (a / "tracking-issues.yaml").write_text("explorations/X1: 14\n")
            (a / "knowledge-queue" / "pages").mkdir(parents=True)
            (a / "knowledge-queue" / "pages" / "a-pitfall.md").write_text(
                "---\n" + yaml.safe_dump({"type": "pitfall", "title": "A pitfall seen while exploring", "status": "draft",
                                          "generated": {"by": "selftest-model", "at": "2026-11-20T00:00:00Z"},
                                          "drafted_from": {"exploration": "X1", "notes": ["NOTE-001"], "by": "agent:curating"}}) + "---\n\n# A pitfall\n")
            blocking = sf._fresh(b / "studies", "B1", start=A(id="B1", question=sf.PLAN["question"], by="agent:coordinating"))
            sf.cmd_test(blocking, A(what="simulation-study", by="agent:analyst"))
            sf.cmd_test(blocking, A(what="working-data", by="agent:analyst"))
            sf.cmd_request_registration(blocking, A(by="agent:coordinating"))
            _status(a, PUB, {"14": ["example-scientist-a"]})
            _status(b, PRIV)
            clones = Reader({PUB: a, PRIV: b})
            c = check(hub, clones)
            ok("check reads every member's pin and lists the versions side by side, naming the member behind the shared version",
               c["result"] == "valid" and [(v["member"], v["pinned"], v["relation"]) for v in c["versions"]] == [(PUB, shared, "same"), (PRIV, "0.20.0", "behind")]
               and any(f"{PRIV} is behind the shared factory: it pins 0.20.0" in w for w in c["warnings"]))
            ok("check warns of a member that names only one person, which can register nothing for real, and of a CODEOWNERS line with one account",
               any(f"{PRIV} names only one person" in w and "can register nothing for real" in w for w in c["warnings"])
               and any(f"{PRIV}'s CODEOWNERS names 1 account(s) for studies/*/registration-request/" in w for w in c["warnings"])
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
            page_ = markdown(rep, w)
            ids = sorted({i["what"] for gr in w["groups"] for i in gr["items"]})
            ok("0.48 words: the hub page shows no item id of a member's waiting list and says each stage in words; the JSON keeps the ids"
               + ("" if ids else " (nothing waits in this fixture)"),
               bool(ids) and not any(f"({i})" in page_ for i in ids) and ", stage " not in page_)
            g0 = gather(hub, Reader(at=url, environ={}))
            md0 = markdown(g0["report"], g0["waiting"])
            ok("a member that cannot be read is never left out silently: it is listed as not read, with why, on the page and in the JSON",
               [x["member"] for x in g0["report"]["not_read"]] == [PRIV] and "no token is in the environment" in md0
               and "## Members not read" in md0 and PRIV in md0.split("## Members not read")[1].split("##")[0])
            gp = gather(hub, clones, show_private=True)
            ok("gathered with --show-private, the private member is shown too, and the page says so",
               {gr["member"] for gr in gp["waiting"]["groups"]} == {PUB, PRIV} and "--show-private" in gp["report"]["privacy"])
            items = {(gr["member"], gr["path"], i["what"]): i for gr in gp["waiting"]["groups"] for i in gr["items"]}
            lk = items[(PUB, "studies/REGISTERING", "registration-request-not-merged")]
            sw = items[(PUB, "explorations/X1", "decision-wanted")]
            dr = items[(PUB, "explorations/X1", "draft-awaiting-the-responsible-scientist")]
            ft = items[(PUB, "studies/FAILING", "a-test-failed")]
            ok("each item says who it waits on: the registration request on the member's CODEOWNERS, the decision on the tracking issue's assignees, "
               "the draft on the CODEOWNERS of the queue, a failed test on no person",
               lk["waits_on"] == ["example-scientist-a", "example-responsible-scientist"] and "CODEOWNERS" in lk["waits_on_from"]
               and sw["waits_on"] == ["example-scientist-a"] and "#14" in sw["waits_on_from"]
               and dr["waits_on"] == ["example-responsible-scientist"] and ft["waits_on"] == [] and "agent:analyst" in ft["waits_on_from"])
            mine = for_person(gp["waiting"], "Example-Responsible-scientist")
            ok("the combined list filtered by person holds only what waits on that login, whatever its case",
               sorted(i["what"] for gr in mine["groups"] for i in gr["items"]) == ["draft-awaiting-the-responsible-scientist", "registration-request-not-merged"]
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
            (a / ".github" / "CODEOWNERS").write_text("studies/ @ex/responsible_scientists\n")
            _g(a, "commit", "-q", "-am", "a team owns the studies")
            g13 = gather(hub, clones)
            team_items = [i for gr in g13["waiting"]["groups"] for i in gr["items"] if "ex/responsible_scientists" in i["waits_on"]]
            c13 = check(hub, clones)
            ok("A6-13: an item a team owns is kept in every person's list and says the team's members are not known here; the check warns that "
               "a team may be of one", team_items and all(for_person(g13["waiting"], p_)["counts"]["items"] >= len(team_items)
                                                          for p_ in ("example-scientist-a", "example-responsible-scientist", "someone-else"))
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
            ok("where names the hub's knowledge base", [run("where", "--hub", str(hub), "--what", x).stdout.strip()
                                                                              for x in PLACES] == [str(hub / x) for x in PLACES])
            # the knowledge base and the hub's own code owners
            page_ = hub / "knowledge" / "a-page.md"
            page_.write_text("---\ntype: pitfall\nstatus: accepted\nverified:\n  - {by: 'human:example-somebody-else', at: '2026-11-27'}\n---\n\n# A page\n")
            c1 = check(hub, clones)
            page_.write_text(page_.read_text().replace("example-somebody-else", "example-responsible-scientist"))
            c2 = check(hub, clones)
            page_.unlink()
            ok("a knowledge page signed by somebody who is not a responsible scientist makes the hub invalid; signed by a responsible scientist it is fine",
               c1["result"] == "invalid" and any("is not a responsible scientist" in p for p in c1["problems"]) and c2["result"] == "valid")
            owners_ = (hub / ".github" / "CODEOWNERS").read_text()
            (hub / ".github" / "CODEOWNERS").write_text(owners_.replace("/knowledge/         @example-responsible-scientist\n", ""))
            c3 = check(hub, clones)
            (hub / ".github" / "CODEOWNERS").write_text(owners_)
            ok("the hub's CODEOWNERS must name a responsible scientist for the knowledge base, or the hub is invalid",
               c3["result"] == "invalid" and any("names nobody for knowledge" in p for p in c3["problems"]))
            cal = waits_on({"what": "waiting-on-the-calendar", "who": "the calendar"}, {"path": "studies/FC"}, {"people": ["alice"]}, None, {})
            ok("0.62 a forecast that waits on the calendar waits on no person of the hub, as a data release does",
               cal[0] == [] and "the calendar" in cal[1])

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
