# The self-test of tools/held_out.py, moved out of it unchanged. Not a tool and not a module of its own: `held_out.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in held_out.py's own globals, so every name here is the tool's, as it was when this stood in the file.

class A:
    def __init__(self, **k):  # the arguments of a command, as the parser gives them
        self.__dict__.update({"from_": None, "until": None, "sites": None, "regions": None, "release": None, "fraction": None, "periods": None,
                              "stac": None, "files": None, "lat_column": None, "lon_column": None, "place": None, "collection": None,
                              "license": None, "ndjson": False, "drop_properties": None, "bbox": None, "registry": None, "csv": None, "out": None,
                              "series_column": None, "release": None, "cadence": None,
                              "draw_over": None, "model": "selftest-model", "by": "agent:analyst", "studies": None, **k})


def describe_here(**k) -> Path:
    """`describe --stac`, as another tool's self-test runs it. Returns the Collection's path. Not part of the tool."""
    cmd_describe(A(**k))
    return Path(k["stac"]) / "collection.json"


def _metadata(tmp: Path) -> Path:
    items = []
    for site in ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10"):
        for year in (2023, 2024):
            items.append({"id": f"{site}-{year}", "site": site, "region": "north" if site < "S06" else "south",
                          "start": f"{year}-01-01", "end": f"{year}-12-31", "count": 40 + int(site[1:]), "release": "v1"})
    return _stac().as_stac(tmp / "metadata", {"what": "test sites", "subject": {"record": "synthetic"}, "items": items,
                                              "releases": [{"name": "v2", "date": "2027-03-01", "expected_items": 20, "expected_count": 900}]})


def selftest() -> int:
    results = []

    def check(name, ok):
        results.append((name, bool(ok)))

    def refused(fn, *args):
        try:
            fn(*args)
        except Refused as r:
            return str(r)
        return ""

    tmp = Path(tempfile.mkdtemp(prefix="held-out-data-selftest-")).resolve()
    quiet = contextlib.redirect_stdout(io.StringIO())  # what the commands print is not the self-test's report
    try:
        quiet.__enter__()
        meta = _metadata(tmp)
        studies = tmp / "studies"
        base = dict(metadata=str(meta), what="w", why="y", unfair="u", studies=str(studies))
        # what the proposing step may read
        values = _stac().as_stac(tmp / "values", {"subject": {"record": "synthetic"}, "items": [{"id": "a", "start": "2024-01-01", "end": "2024-01-02"}]})
        with_value = json.loads((values.parent / "items" / "a.json").read_text())
        with_value["properties"]["elevation"] = 3.2
        (values.parent / "items" / "a.json").write_text(json.dumps(with_value))
        check("a file that carries a measured value (a key that is not metadata) is refused, and the key is named",
              "`elevation`" in refused(propose, A(kind="later-period", from_="2024-01-01", **{**base, "metadata": str(values)})))
        data = tmp / "record.json"
        data.write_text(json.dumps({"what": "a record", "window": {}, "units": "m", "rows": [{"t": "2024-01-01", "h": 1.0}]}))
        check("a data file passed as metadata is refused before anything is counted",
              "this looks like data" in refused(propose, A(kind="later-period", from_="2024-01-01", **{**base, "metadata": str(data)})))
        sneaky = _stac().as_stac(tmp / "sneaky", {"subject": {"r": "s"}, "items": [{"id": "a", "start": "2024-01-01", "end": "2024-01-02", "count": 2.71}]})
        check("a count that is not a whole number (a value in a count's place) is refused",
              "whole number" in refused(propose, A(kind="later-period", from_="2024-01-01", **{**base, "metadata": str(sneaky)})))
        opened = []

        def hook(event, args):
            if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
                mode = str(args[1] if len(args) > 1 and args[1] is not None else "r")
                if "r" in mode and "+" not in mode and "w" not in mode and "a" not in mode:
                    opened.append(os.path.realpath(os.fsdecode(args[0])))
        watching = {"on": False}
        sys.addaudithook(lambda e, a_: hook(e, a_) if watching["on"] else None)
        (tmp / "held-out-values.json").write_text("{}")
        watching["on"] = True
        try:
            propose(A(kind="random", **base))
            propose(A(kind="later-period", from_="2024-01-01", **base))
        finally:
            watching["on"] = False
        own = [p for p in opened if not p.startswith((os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)))
               and not p.endswith((".py", ".pyc", ".so"))]
        check("the proposing step opens the files of the STAC description to read, and nothing beside them (watched by an audit hook)",
              own and set(own) == {str(meta.resolve())} | {str(f.resolve()) for f in (meta.parent / "items").glob("*.json")})
        # the words are required
        check("a proposal without the reason it suits the question, or without what would make it unfair, is refused",
              "`--why`" in refused(propose, A(kind="later-period", from_="2024-01-01", **{**base, "why": " "}))
              and "`--unfair`" in refused(propose, A(kind="later-period", from_="2024-01-01", **{**base, "unfair": ""})))
        check("an agent that does not say which model it is cannot propose",
              "--model" in refused(propose, A(kind="later-period", from_="2024-01-01", model=None, **base)))
        # the four kinds
        later = propose(A(kind="later-period", from_="2024-01-01", **base))["proposal"]
        check("a later period counts what it keeps and what is left to explore, from the metadata",
              later["test_size"]["held_out_Items"] == 10 and later["test_size"]["working_items"] == 10
              and later["test_size"]["held_out_observations"] == sum(40 + i for i in range(1, 11))
              and later["held_out_as"] == "a later period" and later["held_out_for_the_plan"]["window"]["start"] == "2024-01-01"
              and "Not computed here" in "\n".join(in_words(later)))
        site = propose(A(kind="another-site", regions="south", **base))["proposal"]
        check("another region keeps every item of that region, by site", site["members"] == ["S06", "S07", "S08", "S09", "S10"]
              and site["held_out_as"] == "sites never unblinded")
        # the three kinds an exploratory study could once only type, now proposed from the metadata like the others (one list: KINDS)
        cond = propose(A(kind="contrasting-conditions", from_="2023-01-01", until="2023-12-31", **base))["proposal"]
        check("a period of contrasting conditions keeps the items inside it and leaves those before and after it to explore; it needs its end",
              cond["test_size"]["held_out_Items"] == 10 and cond["test_size"]["working_items"] == 10 and cond["held_out_as"] == "a period of contrasting conditions"
              and cond["rule"] == {"from": "2023-01-01", "until": "2023-12-31"}
              and "ends on a date too" in refused(propose, A(kind="contrasting-conditions", from_="2023-01-01", **base)))
        rmeta = _stac().as_stac(tmp / "records", {"what": "two instruments", "subject": {"record": "synthetic"}, "items": [
            {"id": f"{s}-{y}", "series": s, "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 5} for s in ("gauge", "radar") for y in (2023, 2024)]})
        rec = propose(A(kind="another-record", records="radar", **{**base, "metadata": str(rmeta)}))["proposal"]
        check("a different instrument or record keeps the items of the records it names and leaves the rest to explore; it names one",
              rec["members"] == ["radar-2023", "radar-2024"] and rec["test_size"]["working_items"] == 2 and rec["held_out_as"] == "a different instrument or record"
              and "`--records NAME`" in refused(propose, A(kind="another-record", **{**base, "metadata": str(rmeta)})))
        fc = propose(A(kind="forecasts-scored-later", from_="2025-01-01", until="2025-12-31", **base))["proposal"]
        check("forecasts scored later keep a period the metadata has no data for yet, and are refused where it already has some",
              fc["test_size"]["held_out_Items"] == 0 and fc["test_size"]["working_items"] == 20 and fc["held_out_as"] == "forecasts scored later"
              and "does not exist yet" in refused(propose, A(kind="forecasts-scored-later", from_="2024-06-01", **base)))
        nxt = propose(A(kind="next-release", release="v2", **base))["proposal"]
        check("the next release keeps nothing that exists yet and gives the size the metadata expects, saying so",
              nxt["members"] == [] and nxt["test_size"]["held_out_Items"] == 20 and "is not out" in "\n".join(in_words(nxt)))
        check("a proposal that would keep everything, or nothing, is refused",
              "no working data" in refused(propose, A(kind="later-period", from_="2020-01-01", **base))
              and "keeps nothing" in refused(propose, A(kind="later-period", from_="2030-01-01", **base)))
        # the random draw: at the registration, from the merge commit, and nobody's choice (A4-06)
        a1 = A(kind="random", fraction=0.3, out=str(tmp / "p" / "random.yaml"), **base)
        cmd_propose(a1)
        pfile = Path(a1.out)
        p = load(pfile)
        line = [ln for ln in record_lines(studies) if ln.get("proposal_sha256") == sha_file(pfile)][0]
        check("A4-06: a random hold-out draws nothing when it is proposed: no members, no seed and no seed file; it names the items it "
              "will be drawn from and how many, to be drawn at the registration",
              p["members"] == [] and not seed_path(pfile).exists() and line["seed_sha256"] is None and line["members"] == 0
              and p["draw"]["at"] == "the registration" and p["rule"]["k"] == 3 and len(p["draw"]["drawn_from"]) == 10 and "seed_sha256" not in p["draw"])
        tries = []
        for i in range(6):
            ai = A(kind="random", fraction=0.2, out=str(tmp / f"try-{i}" / "p.yaml"), studies=str(tmp / f"try-{i}" / "studies"),
                   **{k: v for k, v in base.items() if k != "studies"})
            cmd_propose(ai)
            tries.append(load(Path(ai.out)))
        kept_hex = secrets.token_hex
        secrets.token_hex = lambda n=32: "0" * (2 * n)  # the fourth attack's choose.py: the randomness the tool once drew a seed from
        try:
            cmd_propose(A(kind="random", fraction=0.2, out=str(tmp / "chosen" / "p.yaml"), studies=str(tmp / "chosen" / "studies"),
                          **{k: v for k, v in base.items() if k != "studies"}))
        finally:
            secrets.token_hex = kept_hex
        chosen = load(tmp / "chosen" / "p.yaml")
        check("A4-06: proposing again and again gives nothing to choose from (six proposals, six times no members), and the randomness the "
              "tool once drew its seed from, replaced, changes nothing", all(x["members"] == [] for x in tries + [chosen])
              and all(x["draw"]["drawn_from"] == tries[0]["draw"]["drawn_from"] for x in tries + [chosen]))
        commit, other = "a" * 40, "b" * 40
        got = draw_at_the_registration(p, commit, sha_file(pfile))
        check("the members come from the registration's merge commit and the proposal alone: the same commit draws the same, another commit "
              "another, and the order of the metadata changes nothing",
              got == draw_at_the_registration(p, commit, sha_file(pfile)) and len(got["members"]) == 3
              and any(draw_at_the_registration(p, c * 40, sha_file(pfile))["members"] != got["members"] for c in "bcdef")
              and draw(got["seed"], list(reversed(p["draw"]["drawn_from"])), 3) == got["members"]
              and got["seed"] == seed_at_the_registration(commit, sha_file(pfile)) and got["seed"] != seed_at_the_registration(other, sha_file(pfile)))
        local_value = "c" * 64
        here = draw_at_the_local_registration(p, local_value, sha_file(pfile)) if "draw_at_the_local_registration" in globals() else {}
        check("local mode: the members come from the first local registration's random value and the proposal alone, drawn apart from any merge "
              "commit of the same digits, and the reveal draws them again from that value (`--local-value`); a reveal with both is refused",
              here.get("members") == draw_at_the_local_registration(p, local_value, sha_file(pfile))["members"] and len(here["members"]) == 3
              and here["seed"] != seed_at_the_registration(local_value, sha_file(pfile)) and here.get("local_value") == local_value
              and refused(cmd_reveal, A(proposal=str(pfile), merge_commit=None, local_value=local_value)) == ""
              and "one of" in refused(cmd_reveal, A(proposal=str(pfile), merge_commit=commit, local_value=local_value)))
        check("a random proposal on the record, still to be drawn, has no problems", problems(pfile, studies) == [])
        drawn_early = tmp / "p" / "drawn-early.yaml"
        drawn_early.write_text(yaml.safe_dump({**p, "members": ["S01", "S02", "S03"], "draw": {**p["draw"], "seed_sha256": "0" * 64}}))
        seed_path(drawn_early).write_text("0" * 64 + "\n")
        check("A4-06: a random hold-out drawn when it was proposed (members listed, a seed recorded or beside it), as the tool once drew "
              "one, is refused: its proposer could draw again until the members suited them",
              any("drawn when its proposal was written" in q for q in problems(drawn_early)))
        handed = io.StringIO()
        with contextlib.redirect_stderr(handed):
            try:
                build_parser().parse_args(["reveal", "--proposal", str(pfile), "--seed-file", str(seed_path(drawn_early)), "--merge-commit", commit])
                handed_in = None
            except SystemExit as gone:
                handed_in = gone.code
        check("A4-06: a seed handed in is refused (the command has no option for one, and refuses it by its exit code and in words), and so "
              "is a reveal with no merge commit; with it, the reveal draws as the unblinding does",
              handed_in == 2 and "unrecognized arguments: --seed-file" in handed.getvalue()
              and "give `--merge-commit`" in refused(cmd_reveal, A(proposal=str(pfile), merge_commit=None))
              and refused(cmd_reveal, A(proposal=str(pfile), merge_commit=commit)) == ""
              and any("drawn when its proposal was written" in q for q in problems(pfile, seed="0" * 64)))
        a2 = A(kind="random", fraction=0.2, out=str(tmp / "p" / "random-2.yaml"), **base)
        cmd_propose(a2)
        check("a second proposal for the same subject is a new line on the record, and the record says how many there are",
              on_record(a2.out, studies) == {"on_record": True, "sha256": sha_file(Path(a2.out)), "for_this_subject": 2, "position": 2})
        check("a proposal is written once: the same path is refused", "already exists" in refused(cmd_propose, a2))
        words = "\n".join(in_words(p, record=on_record(pfile, studies)))
        check("in words, a random hold-out says nobody can choose the members, that they are drawn at the registration from the merge commit, "
              "that a practice draw could be chosen, and where it stands on the record",
              "Nobody can choose the members" in words and "to be drawn at the registration" in words and "merge commit" in words
              and "could be chosen" in words and "number 1" in words and "{" not in words and "Nobody chose the members" not in words)
        # a release binds the data as it stands (found by the first real run of the factory)
        check("a release the metadata does not declare is refused: held-out data is a release the metadata says is coming",
              "not declared in the metadata" in refused(propose, A(kind="next-release", release="v9", **base)))
        check("the next release fixes the cut-off, the last date the metadata lists, and the start is told it",
              nxt["rule"]["cut_off"] == "2024-12-31" and nxt["held_out_as"] == "a new release"
              and "after the cut-off 2024-12-31" in "\n".join(in_words(nxt)))
        old_kind = tmp / "p" / "old-release.yaml"
        old_kind.parent.mkdir(parents=True, exist_ok=True)
        old_kind.write_text(yaml.safe_dump({**nxt, "rule": {"release": "v2"}}))
        check("a proposal of the next release that fixes no cut-off (as the tool wrote one before) has a problem",
              any("fixes no cut-off" in q for q in problems(old_kind)))
        badfile = _stac().as_stac(tmp / "badfile", {"subject": {"r": "s"}, "items": [{"id": "a", "start": "2024-01-01", "end": "2024-01-02"},
                                                                                     {"id": "b", "start": "2024-02-01", "end": "2024-02-02"}]})
        sha1 = json.loads((badfile.parent / "items" / "a.json").read_text())
        sha1["assets"] = {"data": {"href": "a.csv", "roles": ["data"], "file:checksum": "1114" + "ab" * 20}}  # a sha-1 multihash
        (badfile.parent / "items" / "a.json").write_text(json.dumps(sha1))
        bp = propose(A(kind="later-period", from_="2024-02-01", **{**base, "metadata": str(badfile)}))["proposal"]
        check("a file in the description binds only by its sha256: an asset whose checksum is not a sha2-256 multihash binds nothing, "
              "and the proposal lists its Item as having no checksum", "files" not in bp["rule"] and sorted(bp["stac"]["without_checksums"]) == ["a", "b"]
              and "ITEMS WITH NO CHECKSUM" in "\n".join(in_words(bp)) and "files" not in read_metadata(badfile)["meta"])
        # a single long file released monthly, described from its date column
        csvf = tmp / "monthly.csv"
        csvf.write_text("Source,Year,Mean\n" + "".join(f"{src},{y}-{m:02d},{7 + m / 1000:.4f}\n" for src in ("NOAA", "NASA")
                                                        for y in (2023, 2024, 2025) for m in range(1, 13) if (y, src) != (2025, "NASA") and (y, m) <= (2025, 7)))
        cmd_describe(A(csv=str(csvf), date_column="Year", series_column="Source", period="year", subject="record=toy-temperature",
                       what="a toy monthly record", release="next-update", cadence="monthly", stac=str(tmp / "described"), place="global"))
        cmeta = tmp / "described" / "collection.json"
        cm = read_metadata(cmeta)["meta"]
        check("describe writes one Item for each series and year from the date column, with counts, the file by sha256 and the release with its cadence",
              [(i["id"], i["count"], i["end"]) for i in cm["items"] if i["series"] == "NOAA"] == [("NOAA-2023", 12, "2023-12-31"), ("NOAA-2024", 12, "2024-12-31"),
                                                                                                ("NOAA-2025", 7, "2025-07-31")]
              and cm["files"] == [{"name": "monthly.csv", "sha256": sha_file(csvf)}] and sum(i["count"] for i in cm["items"]) == 12 * 4 + 7
              and cm["releases"][0]["cadence"] == "monthly" and cm["releases"][0]["after"] == "2025-07-31")
        check("describe keeps no other column: no measured value is in the description it writes",
              all("7.00" not in f.read_text() and "Mean" not in f.read_text() for f in (tmp / "described").rglob("*.json")))
        num = tmp / "numeric.csv"
        num.write_text("Source,Year,Mean\nA,2024-01,0.5\n")
        check("describe refuses a series column that holds numbers: a series is named, not measured",
              "holds numbers" in refused(describe_rows, num, "Year", "Mean", None, None))
        num.write_text("Source,Year,Mean\nA,January,0.5\n")
        check("describe refuses a file whose date column does not read as dates", "no date" in refused(describe_rows, num, "Year", "Source", None, None))
        cbase = {**base, "metadata": str(cmeta)}
        lp = propose(A(kind="later-period", from_="2025-01-01", **cbase))["proposal"]
        check("a later period on a long series described by year works, without a derived copy of the metadata",
              lp["members"] == ["NOAA-2025"] and lp["test_size"]["held_out_observations"] == 7 and lp["test_size"]["working_items"] == 4)
        nr = propose(A(kind="next-release", release="next-update", periods=24, **cbase))["proposal"]
        check("the next release of a long series gives the size of a stated number of periods from its cadence, from the series still published",
              nr["test_size"]["held_out_periods"] == 24 and nr["test_size"]["held_out_observations"] == 24
              and nr["test_size"]["held_out_window_of"] == {"start": "2025-08-01", "end": "2027-07-31"} and "NOAA" in nr["rule"]["periods"]["per_period_from"]
              and nr["rule"]["files"] == {"monthly.csv": sha_file(csvf)})
        check("and says why it cannot use the record's own variability", "the record's own variability" in nr["test_size"]["not_computed_here"])
        check("the next release keeps the cadence the metadata declares in its rule, for the confirmatory study to count the periods it waits for",
              nr["rule"].get("cadence") == "monthly" and propose(A(kind="next-release", release="next-update", **cbase))["proposal"]["rule"].get("cadence") == "monthly")
        check("a number of periods for a release with no cadence is refused, and says why",
              "declares none" in refused(propose, A(kind="next-release", release="v2", periods=12, **base)))
        # STAC, the default way to describe data
        gauges = tmp / "gauges.csv"
        gauges.write_text("site,time,lat,lon,stage\n" + "".join(f"{s},{y}-{m:02d}-15,{la},{lo},{1 + m / 10:.2f}\n" for s, la, lo in
                                                                 (("A", 30.5, -91.2), ("B", 31.0, -92.0)) for y in (2024, 2025) for m in range(1, 13)))
        cat = tmp / "stac-gauges"
        cmd_describe(A(csv=str(gauges), date_column="time", series_column="site", period="year", subject="record=gauges", what="two gauges",
                       release="next-year", cadence="monthly", stac=str(cat), lat_column="lat", lon_column="lon"))
        col = json.loads((cat / "collection.json").read_text())
        item = json.loads((cat / "items" / "A-2025.json").read_text())
        check("describe writes a STAC Collection and one Item for each series and year, each with its start and end, its place from the "
              "data's own positions, and its file by File Info checksum and size",
              col["type"] == "Collection" and len([ln for ln in col["links"] if ln["rel"] == "item"]) == 4
              and item["properties"]["start_datetime"] == "2025-01-15T00:00:00Z" and item["properties"]["end_datetime"] == "2025-12-15T23:59:59Z"
              and item["properties"]["datetime"] is None and item["geometry"] == {"type": "Point", "coordinates": [-91.2, 30.5]}
              and item["assets"]["data"]["file:checksum"] == "1220" + sha_file(gauges) and item["assets"]["data"]["file:size"] == gauges.stat().st_size
              and col["sf:releases"][0]["after"] == "2025-12-15")
        check("the STAC description keeps no measured value: the stage column is in no file it wrote",
              all("1.30" not in f.read_text() and "stage" not in f.read_text() for f in cat.rglob("*.json")))
        noplace = tmp / "noplace.csv"
        noplace.write_text("time,v\n2024-01-01,1\n2025-01-01,2\n")
        check("data with no position of its own is described only when the person states its place, the whole globe or none",
              "--place global" in refused(cmd_describe, A(csv=str(noplace), date_column="time", series_column=None, period="year", subject="r=x",
                                                           what="w", stac=str(tmp / "np1")))
              and refused(cmd_describe, A(csv=str(noplace), date_column="time", series_column=None, period="year", subject="r=x", what="w",
                                          stac=str(tmp / "np2"), place="none")) == ""
              and json.loads((tmp / "np2" / "items" / "2024.json").read_text())["geometry"] is None
              and "bbox" not in json.loads((tmp / "np2" / "items" / "2024.json").read_text()))
        sbase = {**base, "metadata": str(cat / "collection.json")}
        sp = propose(A(kind="later-period", from_="2025-01-01", **sbase))["proposal"]
        check("a later period proposed from a STAC description binds the query and the held-out Items by ID and checksum, and the working "
              "Items by checksum", sp["members"] == ["A-2025", "B-2025"] and sp["stac"]["query"]["datetime"] == "2025-01-01T00:00:00Z/.."
              and sp["stac"]["query"]["collections"] == ["gauges"] and [i["id"] for i in sp["stac"]["items"]] == ["A-2025", "B-2025"]
              and sp["stac"]["items"][0]["assets"]["data"]["sha256"] == sha_file(gauges) and len(sp["stac"]["working_items"]) == 2
              and sp["subject"] == {"record": "gauges"} and sp["test_size"]["held_out_observations"] == 24)
        sbox = propose(A(kind="later-period", from_="2025-01-01", bbox="-91.5,30,-91,31", **sbase))["proposal"]
        check("a box narrows the held-out Items to those that meet it; the others in the period are in neither, and said so",
              sbox["members"] == ["A-2025"] and sbox["stac"]["query"]["bbox"] == [-91.5, 30.0, -91.0, 31.0]
              and sbox["test_size"]["items_in_neither"] == ["B-2025"])
        snr = propose(A(kind="next-release", release="next-year", **sbase))["proposal"]
        words_nr = "\n".join(in_words(snr))
        check("the next release proposed from STAC binds the query (the collection, after the cut-off) when no Item of it is published, and "
              "says so in words", snr["stac"]["items"] == [] and snr["stac"]["published"] is False and snr["rule"]["cut_off"] == "2025-12-15"
              and snr["stac"]["query"]["datetime"] == "2025-12-16T00:00:00Z/.." and "the registration binds the query itself" in words_nr
              and "As a STAC query" in words_nr)
        cloud = json.loads((cat / "items" / "A-2024.json").read_text())
        cloud["properties"]["eo:cloud_cover"] = 3.5
        (cat / "items" / "A-2024.json").write_text(json.dumps(cloud))
        check("a STAC property the proposing step does not read is refused, and a proposal names it when it is left unread",
              "eo:cloud_cover" in refused(propose, A(kind="later-period", from_="2025-01-01", **sbase))
              and propose(A(kind="later-period", from_="2025-01-01", drop_properties="eo:cloud_cover", **sbase))["proposal"]["stac"]["dropped_unread"] == ["eo:cloud_cover"])
        own = tmp / "own-form.yaml"
        own.write_text(yaml.safe_dump({"subject": {"record": "synthetic"}, "items": [{"id": "a", "start": "2024-01-01", "end": "2024-12-31"}]}))
        own_json = tmp / "own-form.json"
        own_json.write_text(json.dumps({"subject": {"record": "synthetic"}, "items": [{"id": "a", "start": "2024-01-01", "end": "2024-12-31"}]}))
        check("a description in the factory's own form (subject and items, as YAML or JSON) is refused: STAC is the one description the tool reads",
              all("not a STAC description" in refused(propose, A(kind="later-period", from_="2024-06-01", **{**base, "metadata": str(f)})) for f in (own, own_json)))
        pqd = tmp / "pq"
        pqd.mkdir()
        st = _stac()
        con = st.duck([pqd])
        for y in (2024, 2025):
            con.execute(f"COPY (SELECT DATE '{y}-01-01' + i::INTEGER AS day, i * 0.1 AS v FROM range(30) t(i)) TO "
                        f"{st.sql_text(str(pqd / f'{y}.parquet'))} (FORMAT parquet)")
        con.close()
        cmd_describe(A(files=[str(pqd / "2024.parquet"), str(pqd / "2025.parquet")], date_column="day", series_column=None, period="year",
                       subject="record=pq", what="two Parquet files", stac=str(tmp / "stac-pq"), place="global", ndjson=True))
        pcol = json.loads((tmp / "stac-pq" / "collection.json").read_text())
        pitems = [json.loads(ln) for ln in (tmp / "stac-pq" / "items.ndjson").read_text().splitlines()]
        check("Parquet files are described one Item each from their date column, as NDJSON when asked, with the whole globe stated as their place",
              [i["id"] for i in pitems] == ["2024", "2025"] and pitems[1]["properties"]["end_datetime"] == "2025-01-30T23:59:59Z"
              and pitems[0]["bbox"] == [-180.0, -90.0, 180.0, 90.0] and any(ln["rel"] == "items" for ln in pcol["links"])
              and pitems[0]["assets"]["data"]["type"] == "application/vnd.apache.parquet"
              and propose(A(kind="later-period", from_="2025-01-01", **{**base, "metadata": str(tmp / "stac-pq" / "collection.json")}))["proposal"]["members"] == ["2025"])
        # the reviewer's check: written before the work started
        log = tmp / "log.jsonl"
        log.write_text(json.dumps({"kind": "exploration.started", "at": "2000-01-01T00:00:00Z", "data": {"held_out": {}}}) + "\n")
        check("the reviewer's check finds a proposal written after the work it serves started",
              "after the work it serves started" in refused(cmd_check, A(proposal=str(pfile), studies=str(studies), log=str(log))))
        # D2: the tool's own account of the kinds is the list it holds, word for word
        doc = globals().get("__doc__")
        said = re.search(r"There are (\w+) kinds of held-out data", doc or "")
        check("D2: the tool's docstring says as many kinds of held-out data as KINDS holds, and names each",
              bool(said) and said.group(1) == {5: "five", 6: "six", 7: "seven", 8: "eight"}.get(len(KINDS))
              and all(re.search(r"(?m)^  " + re.escape(k) + r" ", doc) for k in KINDS))
        # factory version 0.47.0: a release the metadata dates in the past is not said to be "not out"
        base = {"kind": "next-release", "what": "w", "why_it_suits": "y", "what_would_make_it_unfair": "u", "test_size": {}}
        due = {**base, "rule": {"release": "next-monthly-update", "cut_off": "2016-12-31", "expected_on": "2020-01-01"}}
        coming = {**base, "rule": {"release": "next-monthly-update", "cut_off": "2016-12-31", "expected_on": "2999-01-01"}}
        due_words, coming_words = " ".join(in_words(due)), " ".join(in_words(coming))
        check("0.47 release: a release the metadata dates in the past is not said to be not out: it may be out already, and it exists already",
              "is not out" not in due_words and "may be out already" in due_words and exists_yet(due)[0]
              and "is not out" in coming_words and not exists_yet(coming)[0])
        check("0.48.1 words: a release the metadata dates in the past is not headed \"wait for it\", and one still to come is",
              "wait for it" not in due_words and "(it may be out already)" in due_words and "(wait for it)" in coming_words)
        check("0.48.1 words: what would make the held-out data unfair, in the agent's words, ends before the tool's caution begins",
              "**What would make it unfair.** u. The tool adds" in due_words
              and "**What would make it unfair.** Already a sentence! The tool adds" in " ".join(in_words({**due, "what_would_make_it_unfair": "Already a sentence!"})))
        check("0.48.1 words: the proposal is headed in the scientist's words, the kind of held-out data",
              "**What kind of held-out data.**" in due_words)
        # factory version 0.55.0: working data a seeded work already analysed is never held out
        items = [{"id": f"{sr}-{y}", "series": sr, "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 12} for sr in ("GCAG", "GISTEMP") for y in range(1960, 2017)]
        warm = _stac().as_stac(tmp / "warming", {"what": "monthly global anomalies, GCAG and GISTEMP", "subject": {"record": "global-temperature"},
                                                  "items": items, "releases": [{"name": "next-monthly-update", "cadence": "monthly", "after": "2016-12-31", "date": "2026-11-01"}]})
        s55 = tmp / "s55"
        s55.mkdir()
        seen = {"kind": ANALYSED, "product": "GISTEMP", "version": "v4", "from": "1970-01-01", "until": "2016-12-31", "region": "global",
                "library": "placeholder2019", "cited": "Placeholder (2019)", "title": "A made-up note", "candidate": "dataset-1",
                "in_words": "GISTEMP v4, 1970-01-01 to 2016-12-31, global", "confirmed": {"told_by": "the scientist", "standing": "told the agent"}}
        (s55 / RECORD).write_text(json.dumps(seen) + "\n")
        wb = dict(metadata=str(warm), what="w", why="y", unfair="u", studies=str(s55))
        said = refused(propose, A(kind="later-period", from_="2010-01-01", **wb))
        check("0.55 already analysed: a later period that holds data a seeded work used is refused in plain words, naming the work and what would do",
              "already analysed" in said and "Placeholder (2019)" in said and "GISTEMP from 2010-01-01 to 2016-12-31" in said and "from 2017-01-01 on" in said)
        nxt = propose(A(kind="next-release", release="next-monthly-update", **wb))["proposal"]
        check("0.55 already analysed: on the warming case, the months after 2016 (the next release) are a hold-out the seeded work did not see",
              nxt["already_analysed"]["overlaps"] == "none" and "Working data your own work already analysed" in " ".join(in_words(nxt)))
        check("0.55 already analysed: another record of the same months is not the product the work used, and may be held out",
              bool(propose(A(kind="another-record", records="GCAG", **wb))["proposal"]))
        check("0.55 already analysed: a random hold-out that could draw data the work used is refused",
              "already analysed" in refused(propose, A(kind="random", draw_over="id", **wb)))
        (s55 / RECORD).write_text(json.dumps({**seen, "product": "synthetic", "from": "2023-01-01", "until": "2024-12-31", "region": "north"}) + "\n")
        check("0.55 already analysed: a region the work did not cover may be held out, and the one it covered may not",
              bool(propose(A(kind="another-site", regions="south", metadata=str(meta), what="w", why="y", unfair="u", studies=str(s55)))["proposal"])
              and "already analysed" in refused(propose, A(kind="another-site", regions="north", metadata=str(meta), what="w", why="y", unfair="u", studies=str(s55))))
        early = tmp / "s55b"
        pfile = tmp / "early-proposal.yaml"
        cmd_propose(A(kind="later-period", from_="2010-01-01", out=str(pfile), **{**wb, "studies": str(early)}))
        clean = problems(pfile, early)
        with (early / RECORD).open("a") as f:
            f.write(json.dumps(seen) + "\n")
        check("0.55 already analysed: a proposal written before the work was seeded is refused by the check once the work's data is on the record",
              not clean and any("already analysed" in q for q in problems(pfile, early)))
        # factory version 0.55.0, after the review: names, versions, regions, withdrawals, your library, and what is only noted
        kept_home = os.environ.get("SCIENCE_FACTORY_HOME")
        os.environ["SCIENCE_FACTORY_HOME"] = str(tmp / "r55-home")
        try:
            def meta_of(name, series, region=None, years=range(2000, 2017), extra=None):
                its = [{"id": f"{sr}-{y}", "series": sr, "start": f"{y}-01-01", "end": f"{y}-12-31", "count": 12, **({"region": region} if region else {}),
                        **(extra or {})} for sr in series for y in years]
                return _stac().as_stac(tmp / name, {"what": "test records", "subject": {"record": name}, "items": its})

            def rec(folder, **line):
                folder.mkdir(parents=True, exist_ok=True)
                with (folder / RECORD).open("a") as f:
                    f.write(json.dumps({**seen, **line}) + "\n")
                return dict(what="w", why="y", unfair="u", studies=str(folder))
            r1 = rec(tmp / "r55a", product="ERA5", version=None, region=None, **{"from": "2000-01-01", "until": "2016-12-31"})
            era_land = propose(A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-era", ["ERA5-Land"])), **r1))["proposal"]
            check("0.55 review H1: a seeded ERA5 does not refuse ERA5-Land (another product by its whole name), and the near match is put to the scientist",
                  "near match" in " ".join(era_land["already_analysed"]["notes"]))
            check("0.55 review H1: SST does not refuse HadSST, nor CRU HadCRUT5",
                  bool(propose(A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-sst", ["HadSST"])), **rec(tmp / "r55b", product="SST", **{"from": "2000-01-01", "until": "2016-12-31"}))))
                  and bool(propose(A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-cru", ["HadCRUT5"])), **rec(tmp / "r55c", product="CRU", **{"from": "2000-01-01", "until": "2016-12-31"})))))
            r2 = rec(tmp / "r55d", product="HadCRUT4", version=None, region="global", **{"from": "1970-01-01", "until": "2016-12-31"})
            said = refused(propose, A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-had", ["HadCRUT5"])), **r2))
            check("0.55 review H2: a later version of the same years (HadCRUT5 over a seeded HadCRUT4) is refused as already analysed, a robustness check and never held-out data",
                  "reprocesses years" in said and "robustness check" in said and "version 5" in said)
            r3 = rec(tmp / "r55e", product="GISTEMP v4", version=None, **{"from": "1970-01-01", "until": "2016-12-31"})
            check("0.55 review H2: GISTEMP v4 seeded refuses GISTEMPv5 for the same years",
                  "reprocesses years" in refused(propose, A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-gv5", ["GISTEMPv5"])), **r3)))
            r4 = rec(tmp / "r55f", product="HadCRUT", region="Europe", **{"from": "1970-01-01", "until": "2016-12-31"})
            check("0.55 review H3: a global hold-out over a work's regional data is refused: global contains every region",
                  "already analysed" in refused(propose, A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-glob", ["HadCRUT"], region="global")), **r4)))
            r5 = rec(tmp / "r55g", product="HadCRUT", region="Arctic", **{"from": "1970-01-01", "until": "2016-12-31"})
            sv = propose(A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-sv", ["HadCRUT"], region="Svalbard")), **r5))["proposal"]
            check("0.55 review H3: regions the names cannot compare (Arctic and Svalbard) are said plainly, for the scientist to judge",
                  "could not be compared" in " ".join(sv["already_analysed"]["notes"]) and "For the scientist to judge" in " ".join(in_words(sv)))
            r6 = rec(tmp / "r55h", product="HadCRUT", region=None, **{"from": "1970-01-01", "until": "2016-12-31"})
            rec(tmp / "r55h", kind=WITHDRAWN, product="HadCRUT", region=None, **{"from": "1970-01-01", "until": "2016-12-31"})
            check("0.55 review H1: a dataset the scientist withdrew is no longer working data",
                  bool(propose(A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-wd", ["HadCRUT"])), **r6))["proposal"]))
            lib = tmp / "r55-home" / "library"
            lib.mkdir(parents=True)
            entry = {"id": "placeholder2019", "title": "A made-up note", "authors": ["Placeholder, Pat"], "year": 2019, "own": {"is": "own"},
                     "candidates": [{"id": "dataset-1", "kind": "dataset", "product": "HadCRUT", "version": "5", "from": "1970-01-01", "until": "2016-12-31",
                                     "region": None, "confirmed": {"told_by": "the scientist"}}]}
            (lib / "library.yaml").write_text(yaml.safe_dump({"entries": [entry]}))
            fresh_folder = tmp / "r55-second-repository"
            said = refused(propose, A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-lib", ["HadCRUT"])), what="w", why="y", unfair="u", studies=str(fresh_folder)))
            check("0.55 review H4: a second repository, whose record holds nothing, is still checked against the confirmed datasets in your library",
                  "already analysed" in said and "Placeholder (2019)" in said)
            entry["candidates"][0]["product"] = "CRUTEM"
            (lib / "library.yaml").write_text(yaml.safe_dump({"entries": [entry]}))
            gc = propose(A(kind="later-period", from_="2010-01-01", metadata=str(meta_of("r55-other", ["HadCRUT"])), what="w", why="y", unfair="u", studies=str(fresh_folder)))["proposal"]
            notes = " ".join(gc["already_analysed"]["notes"])
            check("0.55 review M5, M6, H4: another record of the years your work analysed is accepted with a note that it checks the record, a product named "
                  "nowhere in the held-out data is said, and datasets of your library not on this record are named",
                  "checks the record, not that the claim holds" in notes and "is named nowhere in the held-out data" in notes and "not on this record" in notes)
            (lib / "library.yaml").write_text(yaml.safe_dump({"entries": []}))
            gap = reach_of("contrasting-conditions", [], [{"id": "a", "series": "X", "start": "2000-01-01", "end": "2000-12-31"},
                                                        {"id": "b", "series": "X", "start": "2010-01-01", "end": "2010-12-31"}], {}, {"subject": {}})
            check("0.55 review L3: two separate periods of one series stay two spans; spans that touch are merged", len(gap) == 2 and len(reach_of(
                "later-period", [], [{"id": "a", "series": "X", "start": "2000-01-01", "end": "2000-12-31"}, {"id": "b", "series": "X", "start": "2001-01-01", "end": "2001-12-31"}],
                {}, {"subject": {}})) == 1)
            old_p = tmp / "old-proposal.yaml"
            body = yaml.safe_load(pfile.read_text())
            body.pop("held_out_reach", None)
            old_p.write_text(yaml.safe_dump(body))
            check("0.55 review L4: a proposal written before 0.55.0 (no reach) is asked to be proposed again once your work's data is on the record",
                  any("before factory version 0.55.0" in q for q in problems(old_p, early)))
        finally:
            if kept_home is None:
                os.environ.pop("SCIENCE_FACTORY_HOME", None)
            else:
                os.environ["SCIENCE_FACTORY_HOME"] = kept_home
    finally:
        quiet.__exit__(None, None, None)
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in results:
        print(("PASS  " if ok else "FAIL  ") + name)
    good = all(ok for _, ok in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(ok for _, ok in results)} of {len(results)})")
    return 0 if good else 1
