# The self-test of tools/openings.py, moved out of it unchanged. Not a tool and not a module of its own: `openings.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in openings.py's own globals, so every name here is the tool's, as it was when this stood in the file.

def selftest() -> int:
    """Two factories, one dataset, one registry, in throwaway folders and git repositories. Every lock and opening is practice
    (typed by a placeholder person), so this tests the registry's logic, not GitHub."""
    results = []

    def ok(name, cond):
        results.append((name, bool(cond)))
    tmp = Path(tempfile.mkdtemp(prefix="openings-selftest-")).resolve()
    person, fd = "human:throwaway-placeholder", sf.fresh_tool()
    kept_today, kept_model = sf.TODAY, sf.Study.default_model
    sf.Study.default_model = "selftest-model"  # every agent event of this self-test is written under this name
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            reg = init(tmp / "registry")
            ok("a registry is a git repository holding a static STAC catalog, valid against the shipped schemas",
               (reg / ".git").is_dir() and json.loads((reg / "catalog.json").read_text())["type"] == "Catalog" and openings_in(reg) == [])
            # one dataset, described as STAC: two years published, a third to come
            data, cat = tmp / "data", tmp / "dataset"
            data.mkdir()
            col = {"type": "Collection", "stac_version": st.STAC_VERSION, "stac_extensions": [], "id": "river-gauge", "description": "a toy gauge",
                   "license": "other", "extent": {"spatial": {"bbox": [[-91.5, 30.0, -91.0, 31.0]]}, "temporal": {"interval": [["2024-01-01T00:00:00Z", None]]}},
                   "sf:subject": {"record": "river-gauge"}, "sf:releases": [{"name": "2026", "cadence": "yearly", "after": "2025-12-31"}]}
            files = {}
            for y in (2024, 2025):
                files[y] = data / f"{y}.csv"
                files[y].write_text("time,stage\n" + "".join(f"{y}-{m:02d}-01,{m}\n" for m in range(1, 13)))
            items = [st.make_item(f"gauge-{y}", "river-gauge", dt.date(y, 1, 1), dt.date(y, 12, 1), files[y], cat / "items",
                                  [-91.2, 30.5, -91.2, 30.5], "none", {"sf:count": 12}) for y in (2024, 2025)]
            st.write_description(cat, col, items)

            def workspace(name):
                (tmp / name / "studies").mkdir(parents=True)
                return tmp / name

            def proposal(ws, name, **k):
                out = ws / "proposals" / f"{name}.yaml"
                fd.cmd_propose(fd.A(metadata=str(cat / "collection.json"), what="w", why="y", unfair="u", studies=str(ws / "studies"), out=str(out), **k))
                return out

            def study(ws, name, prop, **start):
                s = sf.Study(ws / "studies" / name)
                sf.cmd_start(s, sf.A(id=name, question=sf.PLAN["question"], by="agent:coordinating", **start))
                plan = json.loads(json.dumps(sf.PLAN))
                plan["study"] = name
                window = {"start": "2025-01-01", "end": "2025-12-31"} if "later" in prop.name else {"start": "2026-01-01", "end": "2026-12-31"}
                plan["data"]["held_out"].update(window=window, pair={"record": "river-gauge", "case": name}, fresh_data=os.path.relpath(prop, s.d))
                (s.d / "toy.py").write_text(sf.TOY.replace("POWER", "0.9").replace("TESTED", "None"))
                s.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
                sf.cmd_test(s, sf.A(what="known-answers", by="agent:analysis"))
                sf.cmd_test(s, sf.A(what="working-data", by="agent:analysis"))
                return s

            def lock(s, **k):
                sf.cmd_request_lock(s, sf.A(by="agent:coordinating", registry=k.get("registry")))
                sf.cmd_lock(s, sf.A(by=person, evidence=sf.URL, local_practice=True))

            def opening(s, **k):
                sf.cmd_open_held_out(s, sf.A(test="held-out", by="agent:coordinating", local_practice=True, **k))

            def merge(branch):  # a person merging the pull request, here by git alone
                git(reg, "merge", "-q", "--no-ff", "-m", f"Merge {branch}", branch)

            def refusal(fn, *args, **kw):
                try:
                    fn(*args, **kw)
                except Exception as r:  # noqa: BLE001  the refusal of whichever tool refused
                    if type(r).__name__ != "Refused":
                        raise
                    return str(r)
                return ""
            a_ws, b_ws = workspace("factory-a"), workspace("factory-b")
            sf.TODAY = "2027-03-01"
            # factory A sets aside 2025 (published Items), locks, opens, and the workflow records the opening
            pa = proposal(a_ws, "later-a", kind="later-period", from_="2025-01-01", until="2025-12-31")
            sa = study(a_ws, "STUDY-A", pa)
            lock(sa, registry=str(reg))
            ok("before a lock, the registry is asked and its answer is in the lock request in plain words",
               "records no opening of these Items" in (sa.d / "lock-request" / "EVIDENCE.md").read_text())
            opening(sa, registry=str(reg))
            ok("an agent never writes an opening into the registry", "never by an agent" in refusal(record, reg, sa.d, "agent:coordinating", False))
            ok("a person types one only in practice, and a practice lock is recorded only as practice",
               "only in practice" in refusal(record, reg, sa.d, person, False)
               and "only as practice" in refusal(record, reg, sa.d, "platform:github", False))
            got = record(reg, sa.d, person, True)
            item = json.loads(git(reg, "show", f"{got['branch']}:river-gauge/items/{got['item']}.json").stdout)
            ok("the opening is an Item in a branch of the registry: its datetime, the study, the lock, links derived_from each data Item opened "
               "with its file's checksum, marked practice; the checked-out branch is unchanged until it is merged",
               got["branch"].startswith("practice/") and item["properties"]["sf:study"] == "STUDY-A" and item["properties"]["sf:practice"] is True
               and [(ln["sf:item"], ln["file:checksum"]) for ln in item["links"] if ln["rel"] == "derived_from"] == [("gauge-2025", "1220" + st.sha_file(files[2025]))]
               and git(reg, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == "main" and openings_in(reg) == []
               and st.validate_objects([item])["problems"] == [])
            hub = tmp / "a-hub"
            hub.mkdir()
            git(hub, "init", "-q", "-b", "main")
            (hub / "hub.yaml").write_text("name: a hub\n")
            git(hub, "add", "-A")
            git(hub, "commit", "-q", "-m", "a hub")
            hreg = init(hub / "openings")
            hgot = record(hreg, sa.d, person, True)
            listed = git(hub, "ls-tree", "-r", "--name-only", hgot["branch"]).stdout.split()
            git(hub, "merge", "-q", "--no-ff", "-m", "Merge the opening", hgot["branch"])
            ok("a registry may be a folder of a hub's repository: made there without a repository of its own, an opening is written "
               "under that folder on a branch of the hub, and read from there once merged",
               not (hreg / ".git").exists() and f"openings/river-gauge/items/{hgot['item']}.json" in listed
               and not any(n.startswith("river-gauge/") for n in listed) and [o["id"] for o in openings_in(hreg)] == [hgot["item"]])
            ok("an opening not yet merged is not yet the record: factory B may still propose the same set aside", refusal(
                proposal, b_ws, "later-b0", kind="later-period", from_="2025-01-01", until="2025-12-31", registry=str(reg)) == "")
            merge(got["branch"])
            ok("once merged, a set aside opened by one factory is refused as fresh by the other, in plain words",
               "NOT FRESH" in (r := refusal(proposal, b_ws, "later-b", kind="later-period", from_="2025-01-01", until="2025-12-31", registry=str(reg)))
               and "STUDY-A of the factory" in r and "the Item gauge-2025" in r)
            # the timeline of the dataset: each period, through the same rule (`touches`) the check uses
            def tree_state(*roots):
                return {str(q): q.stat().st_mtime_ns for r_ in roots for q in sorted(Path(r_).rglob("*")) if q.is_file() and ".git" not in q.parts}
            before_tl = tree_state(reg, a_ws / "studies", b_ws / "studies")
            tl = timeline(cat / "collection.json", [a_ws / "studies", b_ws / "studies"], reg)
            by_item = {p_["item"]: p_ for p_ in tl["periods"]}
            told = check(reg, fd.load(b_ws / "proposals" / "later-b0.yaml"))
            ok("the timeline says spent exactly where the registry's check says not fresh, by whom, and fresh where nothing touches a period",
               [p_["item"] for p_ in tl["periods"]] == ["gauge-2024", "gauge-2025"] and by_item["gauge-2025"]["state"] == "spent"
               and any(r["state"] == "spent" and "STUDY-A" in r["by"] and "the Item gauge-2025" in r["what"] for r in by_item["gauge-2025"]["records"])
               and bool(told["before"]) and by_item["gauge-2024"]["state"] == "fresh")
            ok("it lists every record on a period, the local ones too: the opening on factory A's record (by its collection) and factory B's "
               "proposal of the same year",
               any(r["state"] == "spent" and "(this factory)" in r["by"] for r in by_item["gauge-2025"]["records"])
               and any(r["state"] == "set aside" and "later-b0.yaml" in r["by"] for r in by_item["gauge-2025"]["records"])
               and any(ln.get("collection") == "river-gauge" for ln in sf.record_lines(sa) if ln.get("test")))
            alone = timeline(cat / "collection.json", [b_ws / "studies"], None)
            ok("with no registry asked it never says fresh by omission: a period is fresh here only, and says so; without factory A's record "
               "factory B's view of 2025 is its own proposal",
               {p_["item"]: p_["state"] for p_ in alone["periods"]} == {"gauge-2024": "fresh", "gauge-2025": "set aside"}
               and "no shared registry was asked" in alone["periods"][0]["fresh_how"] and alone["registry"].startswith("none asked"))
            md, page = timeline_markdown(tl), timeline_html(tl)
            ok("the timeline writes nothing, and its Markdown and HTML name the periods, states and studies and no measured value",
               tree_state(reg, a_ws / "studies", b_ws / "studies") == before_tl and "| 2025-01-01 to 2025-12-01 | gauge-2025 | spent |" in md
               and "<td>spent</td>" in page and "sf:count" not in md + page and "stage" not in md + page)
            rt = registry_timelines(reg)
            fac_repo = (openings_in(reg)[0]["properties"].get("sf:factory") or {}).get("repository")
            hidden = registry_timelines(reg, [fac_repo])
            ok("a hub's timeline, from its registry alone, lists each Item an opening names and who opened it; on a public page a private "
               "member's study is named only as a private member's (R6-10), and nothing is called fresh",
               [tl_["collection"] for tl_ in rt] == ["river-gauge"] and [p_["item"] for p_ in rt[0]["periods"]] == ["gauge-2025"]
               and "STUDY-A" in rt[0]["periods"][0]["records"][0]["by"] and hidden[0]["periods"][0]["records"][0]["by"] == "a study of a private member"
               and "STUDY-A" not in json.dumps(hidden) and "fresh" not in json.dumps([p_["state"] for p_ in rt[0]["periods"]]))
            # A7-04: a private member's study was named on a public page when the case of its repository differed, or it was practice
            reg4 = init(tmp / "reg-a7-04")
            for n_, fac_, pr_ in (("secret-1", {"alias": "privfac", "repository": None}, True),
                                  ("secret-2", {"alias": "privfac", "repository": "Org/Private"}, False),
                                  ("open-1", {"alias": "pubfac", "repository": "org/public"}, False)):
                (reg4 / f"{n_}.json").write_text(json.dumps({
                    "type": "Feature", "stac_version": st.STAC_VERSION, "id": n_, "geometry": None, "links": [], "assets": {},
                    "collection": "c", "properties": {"datetime": "2026-10-01T00:00:00Z", "sf:study": f"STUDY-{n_.upper()}",
                                                      "sf:factory": fac_, "sf:practice": pr_}}))
            pub4 = registry_timelines(reg4, ["org/private"])
            whos4 = sorted(r["by"] for tl_ in pub4 for p_ in tl_["periods"] for r in p_["records"])
            ok("A7-04: on a public page a private member's study is named only as a private member's when its repository differs in case, "
               "and an opening that names no repository or was typed in practice is withheld too; a public member's study is named",
               whos4 == ["a study of a private member", "a study of a private member", "study STUDY-OPEN-1 of pubfac"]
               and "SECRET" not in json.dumps(pub4)
               and "STUDY-SECRET-1" in json.dumps(registry_timelines(reg4)) and "SECRET-1" not in json.dumps(registry_timelines(reg4, public=True)))
            # D3: a study's own log, without a line of the record: the data its tests read is working, an opening spends it
            d3 = tmp / "d3" / "studies"
            shutil.copytree(sa.d, d3 / "STUDY-A", ignore=shutil.ignore_patterns(".git"))
            shutil.copytree(a_ws / "proposals", d3.parent / "proposals")
            (d3 / "STUDY-W").mkdir()
            (d3 / "STUDY-W" / "study-log.jsonl").write_text(
                json.dumps({"seq": 0, "kind": "study.started", "at": "2026-01-01T00:00:00Z",
                            "data": {"release": {"working": [{"file": "w.csv", "sha256": st.sha_file(files[2024])}]}}}) + "\n"
                + json.dumps({"seq": 1, "kind": "test.run", "at": "2026-01-02T00:00:00Z",
                              "data": {"code": {"{study}/../w.csv": st.sha_file(files[2024])}}}) + "\n")
            tl3 = timeline(cat / "collection.json", [d3], None)
            st3 = {p_["item"]: p_["state"] for p_ in tl3["periods"]}
            ok("D3: with no line of the local record, a period a study's tests read is working and a period its own log says it opened is "
               "spent, never fresh", st3 == {"gauge-2024": "working", "gauge-2025": "spent"}
               and any("STUDY-W" in r["by"] for r in tl3["periods"][0]["records"]))
            # A6-06: an opening by a study with this study's ID in another factory was left out as this study's own
            reg6 = init(tmp / "reg-a6-06")
            (reg6 / "other-factory-STUDY-1.json").write_text(json.dumps({
                "type": "Feature", "stac_version": st.STAC_VERSION, "id": "other-factory-STUDY-1", "geometry": None, "links": [], "assets": {},
                "properties": {"datetime": "2026-10-01T00:00:00Z", "sf:study": "STUDY-1",
                               "sf:factory": {"name": "another-group", "alias": "another-group-factory", "repository": "another-group/studies"},
                               "sf:data_sha256": "1" * 64}}))
            p6 = {"stac": {"collection": "c", "items": [{"id": "x", "assets": {"data": {"sha256": "1" * 64}}}], "query": {}}}
            said6 = {sid: check(reg6, p6, None, sid)["words"] for sid in ("STUDY-1", "STUDY-2")}
            mine6 = check(reg6, p6, None, "STUDY-1", factory={"name": "another-group", "alias": "another-group-factory",
                                                              "repository": "another-group/studies"})["words"]
            ok("A6-06: an opening by a study of the same ID in another factory is not this study's own: STUDY-1 is refused as not fresh, as "
               "STUDY-2 is; only the same study of the same factory (name, alias and repository) is left out",
               all("NOT FRESH" in w and "another-group-factory" in w for w in said6.values()) and "NOT FRESH" not in mine6)
            # A7-10: two copies left with the shipped names, or two practice factories, were one factory to the own-study rule
            reg10 = init(tmp / "reg-a7-10")
            shipped = {"name": "science-factory", "alias": "built-in-example", "repository": "example-org/example-studies"}
            for n_, fac_, pr_ in (("copy-practice", shipped, True), ("copy-real", shipped, False),
                                  ("renamed", {"name": "acme-factory", "alias": "acme", "repository": "Acme/Studies"}, False)):
                (reg10 / f"{n_}.json").write_text(json.dumps({
                    "type": "Feature", "stac_version": st.STAC_VERSION, "id": n_, "geometry": None, "links": [], "assets": {},
                    "properties": {"datetime": "2026-10-01T00:00:00Z", "sf:study": "STUDY-1", "sf:factory": fac_, "sf:practice": pr_,
                                   "sf:data_sha256": {"copy-practice": "2", "copy-real": "3", "renamed": "4"}[n_] * 64}}))
            p10 = {"stac": {"collection": "c", "items": [{"id": "x", "assets": {"data": {"sha256": "2" * 64}}},
                                                          {"id": "y", "assets": {"data": {"sha256": "3" * 64}}}], "query": {}}}
            c10 = check(reg10, p10, None, "STUDY-1", factory=dict(shipped))
            p10r = {"stac": {"collection": "c", "items": [{"id": "z", "assets": {"data": {"sha256": "4" * 64}}}], "query": {}}}
            c10r = check(reg10, p10r, None, "STUDY-1", factory={"name": "acme-factory", "alias": "acme", "repository": "acme/studies"})
            ok("A7-10: an opening of STUDY-1 by a copy left with the shipped names, typed in practice or not, is never this study's own in "
               "another such copy: it is counted, NOT FRESH, and the words say to name the factory and its repository",
               "NOT FRESH" in c10["words"] and {r["id"] for r in c10["before"]} == {"copy-practice", "copy-real"}
               and "procedure.platform.repository" in c10["words"] and len(c10["not_left_out"]) == 3)
            ok("A7-10: a renamed factory's own opening is still left out, its repository compared without regard to case",
               "NOT FRESH" not in c10r["words"] and not c10r["before"] and not any(n_.startswith("renamed ") for n_ in c10r["not_left_out"])
               and identity_problem({"name": "acme-factory", "alias": "acme", "repository": "acme/studies"}) is None
               and identity_problem(shipped) and identity_problem({"name": "a", "alias": "b"}))
            ok("the same file under another Item id is caught by its checksum", any("by its checksum" in h for o in openings_in(reg) for h in touches(o, {
                "collection": "river-gauge", "ids": {"other-id"}, "sums": {st.sha_file(files[2025])}, "query": {}})[0]))
            # A5-04: the same file described under another collection name (as the attack did with river-a and river-b)
            moved = [touches(o, {"collection": "another-name", "ids": {"gauge-2025"}, "sums": {st.sha_file(files[2025])}, "query": {}})
                     for o in openings_in(reg)]
            ok("A5-04: the same file under another collection's name is caught by its checksum, and the other collection is named",
               any(any("by its checksum" in h and "in the collection `river-gauge`" in h for h in how) for how, _n in moved)
               and not any(any(h.startswith("the Item") for h in how) for how, _n in moved))
            q25 = {"collections": ["another-name"], "datetime": "2025-01-01T00:00:00Z/2025-12-31T23:59:59Z", "bbox": None}
            unseen = [touches(o, {"collection": "another-name", "ids": set(), "sums": set(), "query": q25}) for o in openings_in(reg)]
            ok("A5-04: an overlapping query on another collection, with no file in common, is named and not counted",
               all(not how for how, _n in unseen) and any("in the collection `river-gauge`" in n_ for _h, named in unseen for n_ in named))
            cat_b = tmp / "dataset-renamed"  # the same files, described again by another factory under its own collection name
            st.write_description(cat_b, {**col, "id": "river-b"}, [st.make_item(f"b-{y}", "river-b", dt.date(y, 1, 1), dt.date(y, 12, 1), files[y],
                                                                             cat_b / "items", [-91.2, 30.5, -91.2, 30.5], "none", {"sf:count": 12})
                                                                for y in (2024, 2025)])
            out_b = b_ws / "proposals" / "renamed.yaml"
            said_b = refusal(fd.cmd_propose, fd.A(metadata=str(cat_b / "collection.json"), what="w", why="y", unfair="u", studies=str(b_ws / "studies"),
                                                  out=str(out_b), kind="later-period", from_="2025-01-01", until="2025-12-31", registry=str(reg)))
            ok("A5-04: the attack: the same file described again under another collection name is refused as not fresh at the proposal, "
               "by its checksum", "NOT FRESH" in said_b and "by its checksum" in said_b and "river-gauge" in said_b and not out_b.exists())

            ok("recording the same opening twice is refused", "already records" in refusal(record, reg, sa.d, person, True))
            held_now = openings_in(reg)
            (reg / "merged-by-hand" / "deep").mkdir(parents=True)
            (reg / "merged-by-hand" / "deep" / "op.json").write_text(json.dumps({**held_now[0], "id": "moved-by-hand"}))
            moved_ids = [o["id"] for o in openings_in(reg)]
            shutil.rmtree(reg / "merged-by-hand")
            ok("A5-04: an opening merged in another layout of the registry's tree is read too; the catalog and collections are not openings",
               "moved-by-hand" in moved_ids and len(moved_ids) == len(held_now) + 1 and all(o.get("type") == "Feature" for o in held_now))
            # A5-10: the opening asks the catalog again for the Items the lock bound, and compares their files by checksum
            cat_c, c_ws = tmp / "dataset-c", workspace("factory-c")
            st.write_description(cat_c, col, items)
            pc = c_ws / "proposals" / "later-c.yaml"
            fd.cmd_propose(fd.A(metadata=str(cat_c / "collection.json"), what="w", why="y", unfair="u", studies=str(c_ws / "studies"), out=str(pc),
                                kind="later-period", from_="2025-01-01", until="2025-12-31"))
            sc = study(c_ws, "STUDY-C", pc)
            lock(sc)
            it_file = next(q for q in (cat_c / "items").glob("*.json") if json.loads(q.read_text())["id"] == "gauge-2025")
            kept_item = it_file.read_text()
            swapped = json.loads(kept_item)
            for a_ in swapped["assets"].values():
                a_["file:checksum"] = st.multihash("0" * 64)
            it_file.write_text(json.dumps(swapped))
            said_c = refusal(opening, sc)
            ok("A5-10: an Item the lock bound, republished in the catalog with another file after the lock, refuses the opening, unused",
               "republished after the lock" in said_c and "gauge-2025" in said_c and not sc.last("opening.started"))
            gone = json.loads(kept_item)
            gone["id"] = "gauge-2025-renamed"
            it_file.write_text(json.dumps(gone))
            said_gone = refusal(opening, sc)
            it_file.write_text(kept_item)
            ok("A5-10: an Item the lock bound that the catalog no longer lists refuses the opening too; listed again as bound, it opens",
               "is not listed by the catalog now" in said_gone and not sc.last("opening.started")
               and refusal(opening, sc) == "" and sc.last("opening.finished"))

            # the next release, not yet published: two studies, one in each factory, locked before it; then a third locked after an opening
            sf.TODAY = "2026-06-01"
            pc, pd_ = proposal(a_ws, "next-c", kind="next-release", release="2026"), proposal(b_ws, "next-d", kind="next-release", release="2026")
            sc = study(a_ws, "STUDY-C", pc, fresh_data=str(pc), working_data=[str(files[2025])])
            sd = study(b_ws, "STUDY-D", pd_, fresh_data=str(pd_), working_data=[str(files[2025])])
            se = study(b_ws, "STUDY-E", pd_, fresh_data=str(pd_), working_data=[str(files[2025])])
            lock(sc, registry=str(reg))
            lock(sd, registry=str(reg))
            sf.cmd_request_lock(se, sf.A(by="agent:coordinating", registry=str(reg)))  # its request is written while nothing is merged
            sf.TODAY = "2027-03-01"
            files[2026] = data / "2026.csv"
            files[2026].write_text("time,stage\n" + "".join(f"2026-{m:02d}-01,{m}\n" for m in range(1, 13)))
            new = st.make_item("gauge-2026", "river-gauge", dt.date(2026, 1, 1), dt.date(2026, 12, 31), files[2026], cat / "items",
                               [-91.2, 30.5, -91.2, 30.5], "none", {"sf:count": 12})
            (cat / "items" / "gauge-2026.json").write_text(json.dumps(new))
            c = json.loads((cat / "collection.json").read_text())
            c["links"].append({"rel": "item", "href": "./items/gauge-2026.json", "type": "application/geo+json"})
            (cat / "collection.json").write_text(json.dumps(c))
            for s in (sc, sd, se):  # the fetch keeps the release's own rows
                plan = yaml.safe_load(s.plan_path.read_text())
                plan["tests"]["held-out"]["fetch"] = ["{python}", "{study}/toy.py", "fetch-release", "{study}/data/held-out.json"]
                (s.d / "release-rows.json").write_text(json.dumps([{"time": f"2026-{m:02d}", "Mean": 0.5} for m in range(1, 13)]))
                s.plan_path.write_text(yaml.safe_dump(plan, sort_keys=False))
            for s in (sc, sd, se):
                sf.cmd_test(s, sf.A(what="known-answers", by="agent:analysis"))
                sf.cmd_test(s, sf.A(what="working-data", by="agent:analysis"))
            for s in (sc, sd):
                sf.cmd_request_lock(s, sf.A(by="agent:coordinating", registry=str(reg)))
                sf.cmd_lock(s, sf.A(by=person, evidence=sf.URL, local_practice=True))
            import time
            time.sleep(1.1)  # the log's clock counts seconds, and an opening in the same second as a lock counts as before it
            opening(sc, registry=str(reg))
            gc = record(reg, sc.d, person, True)
            merge(gc["branch"])
            sf.cmd_request_lock(se, sf.A(by="agent:coordinating"))  # written without asking the registry: it says so
            ok("a lock request written without the registry says so plainly",
               "No registry of openings was named" in (se.d / "lock-request" / "EVIDENCE.md").read_text())
            time.sleep(1.1)
            sf.cmd_lock(se, sf.A(by=person, evidence=sf.URL, local_practice=True))
            sd_said = io.StringIO()
            with contextlib.redirect_stdout(sd_said):
                opening(sd, registry=str(reg))
            ok("two studies locked before a release both open it: the second is told, plainly, that the first opened it after its lock",
               sd.last("opening.finished") is not None and "after this study's lock" in sd_said.getvalue()
               and "both openings stand" in sd_said.getvalue() and "STUDY-C" in sd_said.getvalue())
            gd = record(reg, sd.d, person, True)
            item_d = json.loads(git(reg, "show", f"{gd['branch']}:river-gauge/items/{gd['item']}.json").stdout)
            ok("an opening of a query bound at the lock links the Items the catalog lists for it, with their checksums",
               [(ln["sf:item"], st.sha_of(ln.get("file:checksum"))) for ln in item_d["links"] if ln["rel"] == "derived_from"]
               == [("gauge-2026", st.sha_file(files[2026]))] and item_d["properties"]["sf:query"]["datetime"].startswith("2026-01-01"))
            e_said = refusal(opening, se, registry=str(reg))
            ok("a study locked after another opened and published the data is told so plainly, and its opening is refused unused",
               "NOT FRESH" in e_said and "STUDY-C" in e_said and "before this study's lock" in e_said and se.last("opening.started") is None)
            sf_ = study(a_ws, "STUDY-F", pc, fresh_data=str(pc), working_data=[str(files[2025])])
            ok("and a lock request that asks the registry after the opening was merged is refused as not fresh, and writes nothing",
               "NOT FRESH" in refusal(sf.cmd_request_lock, sf_, sf.A(by="agent:coordinating", registry=str(reg)))
               and not (sf_.d / "lock-request").exists())
            side = write_index(reg, tmp / "openings.parquet")
            back = st.read_description(tmp / "openings.parquet")
            ok("the stac-geoparquet index of the registry is generated from the merged JSON, checksummed beside it, and never the record",
               side["items"] == 2 and sorted(i["id"] for i in back["items"]) == sorted(o["id"] for o in openings_in(reg))
               and json.loads((tmp / "openings.parquet.json").read_text())["index_sha256"] == st.sha_file(tmp / "openings.parquet")
               and "never the record" in json.loads((tmp / "openings.parquet.json").read_text())["says"])
    finally:
        sf.TODAY, sf.Study.default_model = kept_today, kept_model
        shutil.rmtree(tmp, ignore_errors=True)
    for name, good in results:
        print(("PASS  " if good else "FAIL  ") + name)
    good = all(g for _n, g in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(g for _n, g in results)} of {len(results)})")
    return 0 if good else 1
