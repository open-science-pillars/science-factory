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


PYARROW_TYPES = """# /// script
# requires-python = ">=3.11"
# dependencies = ["pyarrow"]
# ///
import datetime as dt, decimal, os, sys, uuid
import pyarrow as pa, pyarrow.parquet as pq
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
d = pa.array([dt.date(2024, 1, 1)] * 2, pa.date32())
cols = {"null": pa.array([None, None], pa.null()), "bool": pa.array([True, False]), "int8": pa.array([1, 2], pa.int8()),
        "int16": pa.array([1, 2], pa.int16()), "int32": pa.array([1, 2], pa.int32()), "int64": pa.array([1, 2], pa.int64()),
        "uint8": pa.array([1, 2], pa.uint8()), "uint16": pa.array([1, 2], pa.uint16()), "uint32": pa.array([1, 2], pa.uint32()),
        "uint64": pa.array([1, 2], pa.uint64()), "float16": pa.array([1.5, 2.5], pa.float16()), "float32": pa.array([1.5, 2.0], pa.float32()),
        "float64": pa.array([1.5, 2.0]), "decimal128": pa.array([decimal.Decimal("1.50")] * 2, pa.decimal128(5, 2)),
        "decimal256": pa.array([decimal.Decimal("1.50")] * 2, pa.decimal256(40, 2)), "string": pa.array(["a", "b"]),
        "large_string": pa.array(["a", "b"], pa.large_string()), "binary": pa.array([b"a", b"b"]),
        "large_binary": pa.array([b"a", b"b"], pa.large_binary()), "fixed_binary": pa.array([b"ab", b"cd"], pa.binary(2)),
        "date64": pa.array([dt.date(2024, 1, 1)] * 2, pa.date64()), "time32_s": pa.array([dt.time(1, 2, 3)] * 2, pa.time32("s")),
        "time32_ms": pa.array([dt.time(1, 2, 3)] * 2, pa.time32("ms")), "time64_us": pa.array([dt.time(1, 2, 3)] * 2, pa.time64("us")),
        "time64_ns": pa.array([dt.time(1, 2, 3)] * 2, pa.time64("ns")),
        "timestamp_s": pa.array([dt.datetime(2024, 1, 1)] * 2, pa.timestamp("s")), "timestamp_ms": pa.array([dt.datetime(2024, 1, 1)] * 2, pa.timestamp("ms")),
        "timestamp_us_tz": pa.array([dt.datetime(2024, 1, 1)] * 2, pa.timestamp("us", tz="UTC")),
        "timestamp_ns_tz": pa.array([dt.datetime(2024, 1, 1)] * 2, pa.timestamp("ns", tz="UTC")),
        "duration_s": pa.array([dt.timedelta(days=1)] * 2, pa.duration("s")), "list": pa.array([[1], [2]]),
        "large_list": pa.array([[1], [2]], pa.large_list(pa.int64())), "fixed_list": pa.array([[1, 2], [3, 4]], pa.list_(pa.int64(), 2)),
        "struct": pa.array([{"a": 1, "b": "x"}] * 2), "map": pa.array([[("k", 1)], [("k", 2)]], pa.map_(pa.string(), pa.int64())),
        "dictionary": pa.array(["x", "y"]).dictionary_encode(), "list_of_dates": pa.array([[dt.date(2024, 1, 1)]] * 2)}
for name, arr in cols.items():
    pq.write_table(pa.table({"date": d, "c": arr}), os.path.join(out, name + ".parquet"))
for name, arr in (("uuid", lambda: pa.array([uuid.uuid4().bytes] * 2, pa.uuid())), ("json", lambda: pa.array(['{"a": 1}'] * 2, pa.json_()))):
    try:
        pq.write_table(pa.table({"date": d, "c": arr()}), os.path.join(out, name + ".parquet"))
    except Exception:
        pass
pq.write_table(pa.table({"date": d, "c": pa.array([dt.datetime(2024, 1, 1)] * 2, pa.timestamp("ns"))}), os.path.join(out, "int96.parquet"),
               use_deprecated_int96_timestamps=True)
"""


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

        # A7-07: bytes no column holds, an INTERVAL since 1970, and every type DuckDB and pyarrow give a Parquet column
        base7 = tmp / "base7.parquet"
        con = duck([tmp])
        con.execute(f"COPY (SELECT DATE '2024-01-01' + i::INTEGER AS date, i * 0.5 AS v FROM range(300) t(i)) TO {sql_text(str(base7))} (FORMAT parquet)")
        con.execute(f"""COPY (SELECT DATE '2024-01-01' + i::INTEGER AS date, to_days((DATE '2025-03-01' - DATE '1970-01-01') + i % 28) AS since_epoch,
                    TIME '05:37:30' AS clock FROM range(60) t(i)) TO {sql_text(str(tmp / 'interval7.parquet'))} (FORMAT parquet)""")
        con.close()
        raw7 = base7.read_bytes()
        foot7 = len(raw7) - 8 - int.from_bytes(raw7[-8:-4], "little")
        hidden7 = tmp / "hidden7.parquet"
        hidden7.write_bytes(raw7[:foot7] + b"".join(f"2025-03-{d:02d},1.5{d}\n".encode() for d in range(1, 29)) + raw7[foot7:])
        t7 = parquet_table(hidden7, lambda n: n == "date", lambda v, c=None: None)
        copy7 = parquet_copy(hidden7, tmp / "given" / "hidden7.parquet", sha_file(hidden7))
        given7 = (tmp / "given" / "hidden7.parquet").read_bytes()
        check("A7-07: a Parquet file with rows spliced in where no column points reads as its columns only, and the copy a look is given, "
              "written by the tool from those columns' values, holds none of the spliced bytes and every row",
              t7["rows"] == 300 and b"2025-03-01" in hidden7.read_bytes() and b"2025-03" not in given7 and copy7["rows"] == 300
              and copy7["sha256"] == sha_file(tmp / "given" / "hidden7.parquet") and copy7["from_sha256"] == sha_file(hidden7)
              and parquet_table(tmp / "given" / "hidden7.parquet", lambda n: n == "date", lambda v, c=None: None)["rows"] == 300)
        t7i = parquet_table(tmp / "interval7.parquet", lambda n: n in ("date", "since_epoch"), lambda v, c=None: None)
        days7 = (dt.date(2025, 3, 1) - dt.date(1970, 1, 1)).days
        check("A7-07: an INTERVAL, even one named like a time, is not a date column: it is read as whole numbers of days, seconds and "
              "smaller (so 2025-03-01 as days since 1970 is read), and a TIME as whole numbers too",
              t7i["date_columns"] == ["date"] and days7 in t7i["integers"].get("since_epoch", []) and days7 + 27 in t7i["integers"]["since_epoch"]
              and (5 * 3600 + 37 * 60 + 30) in t7i["integers"].get("clock", []))
        check("A7-07: a copy is refused when the file is not the one the fence read, by checksum",
              "is not the file the fence read" in refused(parquet_copy, hidden7, tmp / "given" / "x.parquet", "0" * 64))
        typed = {"BOOLEAN": "true", "TINYINT": "1::TINYINT", "SMALLINT": "1::SMALLINT", "INTEGER": "1", "BIGINT": "1::BIGINT",
                 "HUGEINT": "1::HUGEINT", "UTINYINT": "1::UTINYINT", "USMALLINT": "1::USMALLINT", "UINTEGER": "1::UINTEGER",
                 "UBIGINT": "1::UBIGINT", "UHUGEINT": "1::UHUGEINT", "FLOAT": "1.5::FLOAT", "DOUBLE": "1.5::DOUBLE",
                 "DECIMAL": "1.5::DECIMAL(38,10)", "VARCHAR": "'x'", "JSON": "'{}'::JSON", "ENUM": "'x'::ENUM('x', 'y')", "UUID": "uuid()",
                 "DATE": "DATE '2024-02-01'", "TIMESTAMP": "TIMESTAMP '2024-02-01'", "TIMESTAMP_S": "TIMESTAMP_S '2024-02-01'",
                 "TIMESTAMP_MS": "TIMESTAMP_MS '2024-02-01'", "TIMESTAMP_NS": "TIMESTAMP_NS '2024-02-01'", "TIMESTAMPTZ": "TIMESTAMPTZ '2024-02-01'",
                 "INTERVAL": "INTERVAL 3 DAY", "TIME": "TIME '01:00'", "TIMETZ": "TIMETZ '01:00+02'", "BIT": "'0101'::BIT",
                 "VARINT": "1::VARINT", "UNION": "union_value(a := 1)::UNION(a INT, b VARCHAR)", "LIST": "[1, 2]", "ARRAY": "[1, 2]::INT[2]",
                 "STRUCT": "{'a': 1, 'b': 'x'}", "MAP": "MAP {'a': 1}", "NULL": "NULL", "BLOB": "'\\x00'::BLOB",
                 "VARIANT": "1::VARIANT", "STRUCT OF INTERVAL": "{'a': INTERVAL 1 DAY}", "LIST OF TIME": "[TIME '01:00']",
                 "GEOMETRY": "'POINT(1 2)'::GEOMETRY", "LIST OF BLOB": "['\\x00'::BLOB]"}
        refused_types = {"BLOB", "VARIANT", "STRUCT OF INTERVAL", "LIST OF TIME", "LIST OF BLOB"}
        seen7, wrong7 = {}, []
        for k_, e_ in typed.items():
            f_ = tmp / "types7" / (re.sub(r"\W+", "-", k_.lower()) + ".parquet")
            f_.parent.mkdir(exist_ok=True)
            con = duck([f_.parent])
            try:
                con.execute(f"COPY (SELECT DATE '2024-01-01' AS date, {e_} AS c) TO {sql_text(str(f_))} (FORMAT parquet)")
            except Exception:  # noqa: BLE001  a type this DuckDB cannot write into Parquet is not one a file of it can hold
                seen7[k_] = "not written by this DuckDB"
                continue
            finally:
                con.close()
            why_ = refused(parquet_table, f_, lambda n: n == "date", lambda v, c=None: None)
            seen7[k_] = "refused" if why_ else "read"
            if (k_ in refused_types) != bool(why_):
                wrong7.append(f"{k_}: {seen7[k_]} ({why_[:80]})")
            elif not why_ and refused(parquet_copy, f_, tmp / "types7-given" / f_.name, sha_file(f_)):
                wrong7.append(f"{k_}: read, and not copied")
        check("A7-07: every type DuckDB writes into a Parquet column is read in full and copied, or refused as one the fence cannot bound "
              "(bytes that are no geometry, VARIANT, a length of time or bytes inside a nested type)"
              + (f": wrong for {wrong7}" if wrong7 else ""), not wrong7 and seen7.get("INTERVAL") == "read" and seen7.get("VARIANT") in ("refused", "not written by this DuckDB"))
        geo7 = tmp / "geo7.parquet"
        con = duck([tmp])
        con.execute(f"COPY (SELECT DATE '2024-01-01' AS date, from_hex('{geojson_to_wkb({'type': 'Point', 'coordinates': [1.0, 2.0]}).hex()}') AS geometry) "
                    f"TO {sql_text(str(geo7))} (FORMAT parquet, KV_METADATA {{geo: '{{\"version\": \"1.1.0\", \"primary_column\": \"geometry\", \"columns\": {{\"geometry\": {{\"encoding\": \"WKB\", \"geometry_types\": [\"Point\"]}}}}}}'}})")
        con.close()
        check("A7-07: bytes are let in only as a geometry the file's GeoParquet metadata names, each value a point or polygon in well-known binary",
              not refused(parquet_table, geo7, lambda n: n == "date", lambda v, c=None: None)
              and "not a geometry" in refused(parquet_table, tmp / "types7" / "blob.parquet", lambda n: n == "date", lambda v, c=None: None))
        check("A7-07: a type the fence does not know is refused, never let in, and a nested type is opened to its leaves",
              type_problem("c", "SOMENEWTYPE") and type_problem("c", "STRUCT(a INTEGER, \"b c\" STRUCT(d INTERVAL))")
              and type_problem("c", "MAP(VARCHAR, BLOB)") and not type_problem("c", "STRUCT(a INTEGER, \"b, c\" VARCHAR[], m MAP(VARCHAR, DATE))")
              and type_leaves("DECIMAL(10,2)[]") == ["DECIMAL"])
        # pyarrow's writer: each of its Parquet types, made by a script uv runs with pyarrow (outside this tool's own environment)
        import subprocess
        maker = tmp / "pyarrow_types.py"
        maker.write_text(PYARROW_TYPES)
        made = None
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            made = subprocess.run(["uv", "run", "--no-config", "--quiet", "--script", str(maker), str(tmp / "pa7")], capture_output=True, text=True,
                                  timeout=600, stdin=subprocess.DEVNULL)
        if made is None or made.returncode != 0:
            print("NOTE  A7-07: pyarrow could not be installed here (no network?), so its writer's types were not checked: "
                  + ((made.stderr or "")[-200:] if made else "uv did not run"))
        else:
            wrong_pa, seen_pa = [], {}
            for f_ in sorted((tmp / "pa7").glob("*.parquet")):
                why_ = refused(parquet_table, f_, lambda n: n == "date", lambda v, c=None: None)
                seen_pa[f_.stem] = "refused" if why_ else "read"
                if bool(why_) != (f_.stem in ("binary", "large_binary", "fixed_binary")):
                    wrong_pa.append(f"{f_.stem}: {seen_pa[f_.stem]} ({why_[:80]})")
                elif not why_ and refused(parquet_copy, f_, tmp / "pa7-given" / f_.name, sha_file(f_)):
                    wrong_pa.append(f"{f_.stem}: read, and not copied")
            check(f"A7-07: every type pyarrow writes into Parquet ({len(seen_pa)} files) is read and copied, or refused as bytes (binary, large "
                  "and fixed-size binary)" + (f": wrong for {wrong_pa}" if wrong_pa else ""), len(seen_pa) >= 25 and not wrong_pa)

        check("a static description that links to the network is refused, not followed", "is local" in refused(_local, tmp / "c.json", "https://x.invalid/i.json"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in results:
        print(("PASS  " if ok else "FAIL  ") + name)
    good = all(ok for _, ok in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(ok for _, ok in results)} of {len(results)})")
    return 0 if good else 1
