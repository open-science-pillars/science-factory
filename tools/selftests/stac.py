# The self-test of tools/stac.py, moved out of it unchanged. Not a tool and not a module of its own: `stac.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in stac.py's own globals, so every name here is the tool's, as it was when this stood in the file.

def as_stac(out_dir, meta: dict, assets: dict | None = None) -> Path:
    """The self-tests' way to write a STAC description from the shape the fresh-data tool reads one into (subject, items with
    id, start and end or time or date, site, region, series, release, count, lat and lon; files by name and sha256; releases):
    a Collection and one Item file each. Each Item's assets are the files `assets` gives for its id (`"*"` for every Item), by
    checksum, and the `files` the shape lists, by the sha256 written there. Not validated: what `fresh_data.py describe`
    writes is validated where it is written, and a self-test run without pystac reads STAC all the same. Not part of the tool;
    returns the Collection's path."""
    out_dir = Path(out_dir)
    item_dir = out_dir / "items"
    cid = re.sub(r"[^A-Za-z0-9_.-]+", "-", "-".join(str(v) for v in (meta.get("subject") or {}).values())).strip("-").lower() or "data"
    items, days = [], []
    for it in meta["items"]:
        first = it.get("start") or it.get("time") or it.get("date")
        last = it.get("end") or it.get("time") or it.get("date")
        props = {"datetime": None, "start_datetime": iso(dt.date.fromisoformat(str(first))), "end_datetime": iso(dt.date.fromisoformat(str(last)), True)}
        days += [str(first), str(last)]
        for k in ("site", "region", "series", "release", "count"):
            if k in it:
                props[f"sf:{k}"] = it[k]
        box = [it["lon"], it["lat"], it["lon"], it["lat"]] if "lat" in it and "lon" in it else None
        geom, box = geometry_of(box, "none")
        sx = {"type": "Feature", "stac_version": STAC_VERSION, "stac_extensions": [FILE_EXT], "id": it["id"], "geometry": geom,
              **({"bbox": box} if box else {}), "properties": props, "links": [], "collection": cid, "assets": {}}
        for n, f in enumerate([Path(x) for x in (assets or {}).get(it["id"], (assets or {}).get("*", []))]):
            sx["assets"][f"data-{n}" if n else "data"] = {"href": os.path.relpath(f, item_dir), "roles": ["data"],
                                                          "file:checksum": multihash(sha_file(f)), "file:size": f.stat().st_size}
        for n, fl in enumerate(meta.get("files") or []):
            sx["assets"][f"file-{n}"] = {"href": fl["name"], "roles": ["data"], "file:checksum": MULTIHASH_SHA256 + str(fl["sha256"])}
        items.append(sx)
    col = {"type": "Collection", "stac_version": STAC_VERSION, "stac_extensions": [], "id": cid, "description": meta.get("what") or "a self-test's data",
           "license": "other", "extent": {"spatial": {"bbox": [list(GLOBAL)]}, "temporal": {"interval": [[f"{min(days)}T00:00:00Z", f"{max(days)}T23:59:59Z"]]}},
           "sf:subject": meta.get("subject") or {}}
    if meta.get("releases"):
        col["sf:releases"] = meta["releases"]
    return write_description(out_dir, col, items, ndjson=False, validate=False)["collection"]


def selftest() -> int:
    results = []

    def check(name, ok):
        results.append((name, bool(ok)))

    def refused(fn, *args, **kw):
        try:
            fn(*args, **kw)
        except Refused as r:
            return str(r) or "refused"
        return ""
    tmp = Path(tempfile.mkdtemp(prefix="stac-selftest-")).resolve()
    try:
        data = tmp / "data"
        data.mkdir()
        files = []
        for m in range(1, 4):
            f = data / f"2025-{m:02d}.csv"
            f.write_text("time,lat,lon,value\n" + "".join(f"2025-{m:02d}-{d:02d},{30 + m},{-90 - m},{d / 7:.3f}\n" for d in range(1, 11)))
            files.append(f)
        col = {"type": "Collection", "stac_version": STAC_VERSION, "stac_extensions": [], "id": "toy-gauges", "description": "a toy record",
               "license": "other", "extent": {"spatial": {"bbox": [[-93.0, 31.0, -91.0, 33.0]]},
                                              "temporal": {"interval": [["2025-01-01T00:00:00Z", "2025-03-31T23:59:59Z"]]}},
               "sf:subject": {"record": "toy"}}
        items = [make_item(f"toy-2025-{m:02d}", "toy-gauges", dt.date(2025, m, 1), dt.date(2025, m, 10), files[m - 1], tmp / "cat" / "items",
                           [-90.0 - m, 30.0 + m, -90.0 - m, 30.0 + m], "none", {"sf:count": 10}) for m in range(1, 4)]
        got = write_description(tmp / "cat", col, items)
        check("a Collection and its Items, one for each file, with File Info checksums and sizes, are written as static JSON and "
              "validate against the STAC schemas shipped in pystac, nothing fetched", got["items"] == 3 and not got["ndjson"]
              and "no schema was fetched" in str(got["validated"]) and (tmp / "cat" / "items" / "toy-2025-02.json").is_file())
        desc = read_description(tmp / "cat" / "collection.json")
        a0 = assets_of(desc["items"][0])["data"]
        check("an asset's checksum is the sha256 of its file, as a sha2-256 multihash, and its href is relative",
              a0["sha256"] == sha_file(files[0]) and not str(a0["href"]).startswith("/") and a0["size"] == files[0].stat().st_size)
        bad = json.loads(json.dumps(items[0]))
        bad["properties"].pop("start_datetime")
        check("an Item with no datetime and no start is refused by the schema", validate_objects([bad])["problems"])
        unknown = json.loads(json.dumps(items[0]))
        unknown["stac_extensions"] = ["https://example.invalid/schema.json"]
        check("an extension whose schema is not shipped is said to be not validated, and nothing is fetched",
              any("not validated" in q for q in validate_objects([unknown])["problems"]))
        check("writing over a folder that holds files is refused", "already holds files" in refused(write_description, tmp / "cat", col, items))
        many = write_description(tmp / "nd", col, json.loads(json.dumps(items)), ndjson=True)
        nd = read_description(tmp / "nd" / "collection.json")
        check("many Items are written as one NDJSON file the Collection links to, and read back the same",
              many["ndjson"] and [i["id"] for i in nd["items"]] == [i["id"] for i in desc["items"]])
        meta = to_metadata(desc)
        check("the description reads into the fresh-data tool's form: subject, items with their dates and counts, files by checksum",
              meta["meta"]["subject"] == {"record": "toy"} and meta["meta"]["items"][1] == {"id": "toy-2025-02", "start": "2025-02-01",
                                                                                           "end": "2025-02-10", "count": 10}
              and {f["name"] for f in meta["meta"]["files"]} == {"2025-01.csv", "2025-02.csv", "2025-03.csv"})
        cloudy = json.loads(json.dumps(desc))
        cloudy["items"][0]["properties"]["eo:cloud_cover"] = 12.5
        check("a property a proposal does not read (a measured value, such as cloud cover) is refused, and left unread when named",
              "eo:cloud_cover" in refused(to_metadata, cloudy) and to_metadata(cloudy, drop=["eo:cloud_cover"])["stac"]["dropped"] == ["eo:cloud_cover"])
        q = query_of("toy-gauges", "2025-02-01", None)
        hit = search(str(tmp / "cat" / "collection.json"), q)
        check("a query by collection and a time after a cut-off finds the Items after it", coverage(hit["items"])["ids"] == ["toy-2025-02", "toy-2025-03"])
        box = search(str(tmp / "cat" / "collection.json"), query_of("toy-gauges", None, None, [-92.5, 31.5, -91.5, 32.5]))
        check("a query with a bounding box keeps only the Items that meet it", coverage(box["items"])["ids"] == ["toy-2025-02"])
        ndq = search(str(tmp / "nd" / "items.ndjson"), q)
        check("the same query over NDJSON runs in DuckDB and finds the same Items", coverage(ndq["items"])["ids"] == ["toy-2025-02", "toy-2025-03"]
              and "DuckDB" in ndq["how"])
        side = write_index(tmp / "cat" / "collection.json", tmp / "index.parquet")
        back = read_description(tmp / "index.parquet")
        check("the stac-geoparquet index is generated from the JSON with DuckDB, read back with its geometry and checksums, and its "
              "checksums sit beside it", side["items"] == 3 and [i["id"] for i in back["items"]] == ["toy-2025-01", "toy-2025-02", "toy-2025-03"]
              and back["items"][0]["geometry"]["type"] == "Point" and assets_of(back["items"][0])["data"]["sha256"] == sha_file(files[0])
              and index_problems(tmp / "index.parquet") == [])
        (tmp / "cat" / "items" / "toy-2025-03.json").write_text((tmp / "cat" / "items" / "toy-2025-03.json").read_text().replace('"sf:count": 10', '"sf:count": 9'))
        check("an index whose description changed is stale and said so: it is rebuilt, never trusted", any("has changed since" in q for q in index_problems(tmp / "index.parquet")))
        con = duck([data])
        tries = {}
        for name, sql in (("remote", "SELECT * FROM read_csv('https://example.invalid/x.csv')"), ("install", "INSTALL httpfs"),
                          ("load", "LOAD httpfs"), ("unlock", "SET enable_external_access = true"), ("outside", f"SELECT * FROM read_csv({sql_text(str(tmp / 'index.parquet.json'))})")):
            try:
                con.execute(sql)
                tries[name] = "ran"
            except Exception as e:  # noqa: BLE001
                tries[name] = type(e).__name__
        inside = con.execute(f"SELECT count(*) FROM read_csv({sql_text(str(files[0]))})").fetchone()[0]
        con.close()
        check("the tools' own DuckDB reads what it is given, and cannot read a remote file, install or load an extension, unlock its "
              "settings or read a file outside what it was given", inside == 10 and all(v != "ran" for v in tries.values()))
        pq = tmp / "t.parquet"
        con = duck([tmp])
        con.execute(f"COPY (SELECT DATE '2025-01-01' + i::INTEGER AS day, 'S' || (i % 3) AS site, i * 0.5 AS v FROM range(40) t(i)) TO {sql_text(str(pq))} (FORMAT parquet)")
        con.close()
        tab = parquet_table(pq, lambda n: n == "day", lambda v, c=None: None)
        check("a Parquet file's date column is read by its statistics and in full, with its text columns",
              is_parquet(pq) and tab["rows"] == 40 and tab["date_columns"] == ["day"] and tab["row_groups"] and tab["undated"] == 0
              and max(b for _a, b, _n in tab["dated"]) == dt.date(2025, 2, 9) and sorted(tab["text"]["site"]) == ["S0", "S1", "S2"])

        class Fake:
            def __init__(self, pages):
                self.pages, self.asked = pages, []

            def open(self, req, timeout=None):
                self.asked.append((req.get_method(), req.full_url, json.loads(req.data) if req.data else None))
                return io.BytesIO(json.dumps(self.pages.pop(0)).encode())
        page2 = {"features": [desc["items"][2]], "links": []}
        fake = Fake([{"features": [desc["items"][1]], "links": [{"rel": "next", "href": "https://stac.example.invalid/search?page=2", "method": "GET"}]}, page2])
        api = api_search("https://stac.example.invalid", q, opener=fake)
        check("a STAC API is asked by its item search, with the query in the body, and its next link followed",
              coverage(api["items"])["ids"] == ["toy-2025-02", "toy-2025-03"] and fake.asked[0][0] == "POST"
              and fake.asked[0][2]["collections"] == ["toy-gauges"] and fake.asked[1][0] == "GET")
        away = Fake([{"features": [], "links": [{"rel": "next", "href": "https://elsewhere.invalid/search"}]}])
        check("a next link that leaves the API's host is not followed", "leaves its own" in refused(api_search, "https://stac.example.invalid", q, away))
        hops = {"another scheme": "http://stac.example.invalid/search?page=2", "another port": "https://stac.example.invalid:8443/search?page=2"}
        check("A5-10: a next link to the same host by another scheme or port is not followed either (" + ", ".join(hops) + ")",
              all("leaves its own scheme, host or port" in refused(api_search, "https://stac.example.invalid", q,
                                                                 Fake([{"features": [], "links": [{"rel": "next", "href": h}]}, {"features": [], "links": []}])) for h in hops.values()))
        same = SameOrigin(("https", "stac.example.invalid", None))
        asked_at = urllib.request.Request("https://stac.example.invalid/search")
        moved = {}
        for label, where in (("another host", "https://elsewhere.invalid/x"), ("another scheme", "http://stac.example.invalid/x"),
                             ("another port", "https://stac.example.invalid:9/x")):
            try:
                same.redirect_request(asked_at, io.BytesIO(b""), 302, "Found", {}, where)
                moved[label] = "followed"
            except urllib.error.HTTPError as e:
                moved[label] = "refused" if "is not followed" in str(e.msg) else "other"
        check("A5-10: an HTTP redirect from the catalog to another host, scheme or port is not followed; one on its own origin is",
              set(moved.values()) == {"refused"} and same.redirect_request(asked_at, io.BytesIO(b""), 302, "Found", {},
                                                                          "https://stac.example.invalid/search?b=1") is not None)
        nest = tmp / "nested.parquet"  # A5-02: what the attack hid in a Parquet file, each where the top-level date column did not see it
        con = duck([tmp])
        con.execute(f"COPY (SELECT DATE '2024-06-01' AS day, [DATE '2025-03-01'] AS obs_list, {{'t': DATE '2025-05-01', 'v': 4242.4242}} AS reading, "
                    f"'2025-07-04' AS label, 20200 AS k, MAP {{'2025-08-01': 7.7}} AS m, 1.5 AS v FROM range(2)) TO {sql_text(str(nest))} "
                    "(FORMAT parquet, KV_METADATA {note: 'SITEB 2025-09-09 value 4242.4242'})")
        con.close()
        tab = parquet_table(nest, lambda n: n == "day", lambda v, c=None: None)
        said_text = "\n".join(tab["texts"])
        check("A5-02: the fence's reading of a Parquet file holds every column at every depth as text (a list, a struct, a map's keys, a "
              "text column), the footer's key-value metadata, and every whole number at any depth",
              all(d in said_text for d in ("2025-03-01", "2025-05-01", "2025-07-04", "2025-08-01", "2025-09-09", "SITEB"))
              and tab["integers"].get("k") == [20200] and "v" not in tab["integers"])

        # A6-01: a column name that rewrites the fence's query. `d" + "z` beside `d` and a `z` of zeros: pasted between quotes, every
        # query read `"d" + "z"`, the harmless `d`, in place of the column that holds 2025.
        inj = tmp / "inj.parquet"
        con = duck([tmp])
        con.execute(f"""COPY (SELECT DATE '2024-03-01' + i::INTEGER AS d, DATE '2025-03-01' + i::INTEGER AS "d"" + ""z", 0 AS z,
                    'it''s' AS "q'uote", i * 0.5 AS v FROM range(50) t(i)) TO {sql_text(str(inj))} (FORMAT parquet)""")
        con.execute(f"""COPY (SELECT DATE '2024-03-01' + i::INTEGER AS d, (20150 + i)::INTEGER AS "d"" - ""d"" + ""d", 'x' AS "t"" FROM x --"
                    FROM range(5) t(i)) TO {sql_text(str(tmp / 'inj2.parquet'))} (FORMAT parquet)""")
        con.execute(f"""COPY (SELECT DATE '2024-03-01' AS "a{chr(10)}b") TO {sql_text(str(tmp / 'nl.parquet'))} (FORMAT parquet)""")
        con.close()
        def read_or_none(f):
            try:
                return parquet_table(f, lambda n: False, lambda v, c=None: None)
            except Refused:
                return {"date_columns": [], "dated": [(dt.date.min, dt.date.min, 0)], "row_groups": [], "integers": {}, "text": {}}
        tab = read_or_none(inj)
        check("A6-01: a column named `d\" + \"z` is read as itself, not as the expression its name spells: the fence sees the 2025 dates "
              "it holds, in full (the last 2025-04-19) and in its statistics",
              tab["date_columns"] == ["d", 'd" + "z'] and max(b for _a, b, _n in tab["dated"]) == dt.date(2025, 4, 19)
              and any(g["column"] == 'd" + "z' and str(g["max"]).startswith("2025-04-19") for g in tab["row_groups"]))
        tab2 = read_or_none(tmp / "inj2.parquet")
        check("A6-01, variations: a name that spells another expression, and one that spells a comment, are read as the columns they are "
              "(their whole numbers, their text)", tab2["integers"].get('d" - "d" + "d') == list(range(20150, 20155))
              and tab2["text"].get('t" FROM x --') == ["x"] and tab["text"].get("q'uote") == ["it's"])
        check("A6-01: a column name holding a control character (a new line) is refused: the fence reads a column it can name exactly, or "
              "nothing", "cannot quote it safely" in refused(parquet_table, tmp / "nl.parquet", lambda n: False, lambda v, c=None: None)
              and sql_ident('a"b') == '"a""b"')
        import inspect
        body = inspect.getsource(parquet_table)
        check("A6-01: no query of the fence's reading of a Parquet file is built from a column's name: columns by position, the path and "
              "the statistics' column as parameters", "#{pos[" in body and "#{i}" in body and 'f\'"{c}"\'' not in body
              and '"{n}"' not in body and "sql_text(c)" not in body)
        whole = tmp / "whole.parquet"
        con = duck([tmp])
        con.execute(f"""COPY (SELECT DATE '2024-03-01' + i::INTEGER AS d, (20250301 + i)::DECIMAL(8,0) AS code, (20150 + i)::DOUBLE AS reading,
                    (20160 + i)::DECIMAL(10,2) AS dec2, [20170.0 + i] AS lst, 0.5 + i AS frac FROM range(20) t(i)) TO {sql_text(str(whole))} (FORMAT parquet)""")
        con.close()
        tw = parquet_table(whole, lambda n: n == "d", lambda v, c=None: None)
        check("A6-08: whole-valued DECIMAL(8,0), DECIMAL(10,2) and DOUBLE values, and whole floats inside a list, are read as whole numbers "
              "(as dates written as numbers); a value with a fractional part is not",
              tw["integers"].get("code", [None])[0] == 20250301 and tw["integers"].get("reading", [None])[0] == 20150
              and tw["integers"].get("dec2", [None])[0] == 20160 and tw["integers"].get("lst", [None])[0] == 20170 and "frac" not in tw["integers"])

        check("a static description that links to the network is refused, not followed", "is local" in refused(_local, tmp / "c.json", "https://x.invalid/i.json"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in results:
        print(("PASS  " if ok else "FAIL  ") + name)
    good = all(ok for _, ok in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(ok for _, ok in results)} of {len(results)})")
    return 0 if good else 1
