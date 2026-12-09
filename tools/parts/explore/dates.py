# Part of tools/explore.py: the one reader of the dates of a data file's rows, and the sandbox's reading of text, JSON and Parquet. Not a tool and not a module of its own: explore.py runs this file from its source
# text in its own globals at the place it stood (`_part("dates")`), so every name here is the tool's and the tool's are its.

# ---- one reader of the dates of the rows of a data file, for a release held out (A4-07, A4-08) ----------------------
# Under a release held out, the sandbox, the start and the unblinding read a data file row by row. A row's date comes from a
# column (or a key) named like a time, from the year, month, day or day-of-year columns together, or from any cell that
# reads as a whole date. The forms read: a day as year, month and day with a hyphen, a slash or a point, or run together
# as eight digits; a month as year and month, or six digits in a date column; a year in a year column; a day of the year
# (2025-015, or a year and a doy column); an ISO week (2025-W03-2); day or month first with the year last, read both
# ways; a month by its English name, with or without a day (Jan 2025, 15 January 2025, 2025 Jan 15); a timestamp with a
# time and a time zone (read in its own zone and in UTC, and a row is taken at whichever of the two days counts against
# it); in a date column, a decimal year (2025.0417), and seconds or milliseconds since 1970. A tabular file (CSV, TSV,
# JSON rows) in which any row is dated, or any column is named like a time, has every row dated, or it is refused: a
# row the reader cannot date may be a row of the release. Other text is read for the dates it holds, as before.
DATE_COLUMN_WORDS = ("date", "time", "epoch", "unix", "timestamp", "period", "when", "yyyymm", "doy", "day_of_year", "dayofyear", "decimal_year")
DATE_COLUMN_NAMES = set(TIME_KEYS) | {"ts", "t_s", "seconds", "ms", "year", "yr", "month", "mon", "mo", "day", "dy", "dom"}
ISO_WHEN = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2})(?:[.,]\d+)?)?\s*(Z|[+-]\d{2}(?::?\d{2})?)?$", re.I)
MONTH_NAME = r"(" + "|".join(MONTHS) + r")[a-z]*\.?"
NAMED_MONTH = [re.compile(rf"^{MONTH_NAME}[\s,.-]*(\d{{4}})$", re.I), re.compile(rf"^(\d{{4}})[\s,.-]*{MONTH_NAME}$", re.I)]


def date_column(name) -> bool:
    n = re.sub(r"[^a-z0-9_]", "_", str(name or "").strip().casefold())
    return n in DATE_COLUMN_NAMES or any(w in n for w in DATE_COLUMN_WORDS)


def span_words(a: dt.date, b: dt.date) -> str:
    """A span of days as it would be written: a day, a month (2026-08), a year, or the first and last days."""
    if a == b:
        return a.isoformat()
    if a.day == 1 and (a.year, a.month) == (b.year, b.month) and (b + dt.timedelta(days=1)).day == 1:
        return a.isoformat()[:7]
    if (a.month, a.day, b.month, b.day) == (1, 1, 12, 31) and a.year == b.year:
        return str(a.year)
    return f"{a.isoformat()} to {b.isoformat()}"


def _month(y: int, m: int) -> tuple:
    first = dt.date(y, m, 1)
    return first, (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))


def read_date(value, column=None) -> tuple | None:
    """(the first day, the last day) a cell stands for, or None when it is no date this reader knows. `column` is the name
    of the cell's column or key: numbers are read as times only in a date column."""
    import unicodedata
    named = date_column(column) if column is not None else False
    col = re.sub(r"[^a-z0-9_]", "_", str(column or "").strip().casefold())
    try:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, (int, float)):
            if value != value or not named:
                return None
            if isinstance(value, int) or float(value).is_integer():
                n = int(value)
                if col in ("year", "yr") and 1000 <= n <= 2999:
                    return dt.date(n, 1, 1), dt.date(n, 12, 31)
                if 18000101 <= n <= 22001231:
                    d = dt.date(n // 10000, n // 100 % 100, n % 100)
                    return d, d
                if 180001 <= n <= 220012 and 1 <= n % 100 <= 12:
                    return _month(n // 100, n % 100)
            if 1800 <= value <= 2200 and not float(value).is_integer():  # a decimal year
                y = int(value)
                d = dt.date(y, 1, 1) + dt.timedelta(days=int((value - y) * (366 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 365)))
                return d, d
            s = value / 1000 if value >= 1e11 else value
            if 3e8 <= s <= 8e9:
                d = dt.datetime.fromtimestamp(s, dt.timezone.utc).date()
                return d, d
            return None
        text = unicodedata.normalize("NFKC", str(value)).translate(HYPHENS).strip().strip('"').strip()
        if not text or len(text) > 64:
            return None
        if re.fullmatch(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?", text):
            num = float(text)
            if re.fullmatch(r"\d{8}", text) and 18000101 <= int(text) <= 22001231:
                d = dt.date(int(text[:4]), int(text[4:6]), int(text[6:]))
                return d, d
            return read_date(int(num) if num.is_integer() and "." not in text else num, column) if named else None
        m = ISO_WHEN.match(text)
        if m:
            y, mo, d, h, mi = (int(m.group(i)) for i in range(1, 6))
            local = dt.datetime(y, mo, d, h, mi, int(m.group(6) or 0))
            zone = m.group(7)
            if zone and zone.upper() != "Z":
                sign = 1 if zone[0] == "+" else -1
                digits = zone[1:].replace(":", "")
                off = dt.timedelta(hours=int(digits[:2]), minutes=int(digits[2:4] or 0))
                utc = (local - sign * off).date()
            else:
                utc = local.date()
            return min(local.date(), utc), max(local.date(), utc)
        m = re.fullmatch(r"(\d{4})\s?[-/.]\s?(\d{1,2})\s?[-/.]\s?(\d{1,2})", text)
        if m:
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            return d, d
        m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})", text)
        if m and 1 <= int(m.group(2)) <= 12:
            return _month(int(m.group(1)), int(m.group(2)))
        m = re.fullmatch(r"(\d{4})-?(\d{3})", text) if "-" in text or named else None
        if m and 1 <= int(m.group(2)) <= 366:
            d = dt.date(int(m.group(1)), 1, 1) + dt.timedelta(days=int(m.group(2)) - 1)
            return d, d
        m = re.fullmatch(r"(\d{4})-?W(\d{2})(?:-?(\d))?", text, re.I)
        if m:
            first = dt.date.fromisocalendar(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))
            return first, (first if m.group(3) else first + dt.timedelta(days=6))
        m = re.fullmatch(r"(\d{1,2})\s?[-/.]\s?(\d{1,2})\s?[-/.]\s?(\d{4})", text)
        if m:
            ways = []
            for mo, d in ((int(m.group(2)), int(m.group(1))), (int(m.group(1)), int(m.group(2)))):
                with contextlib.suppress(ValueError):
                    ways.append(dt.date(int(m.group(3)), mo, d))
            return (min(ways), max(ways)) if ways else None
        for pat in NAMED_MONTH:
            m = pat.fullmatch(text)
            if m:
                g = m.groups()
                y, name = (int(g[1]), g[0]) if g[0][:1].isalpha() else (int(g[0]), g[1])
                return _month(y, MONTHS.index(name[:3].lower()) + 1)
        found = dates_in(text) if NAMED.fullmatch(text) or YMD.fullmatch(text) else []
        if found:
            return min(found), max(found)
    except (ValueError, OverflowError, OSError):
        return None
    return None


def _row_date(cells: dict) -> list:
    """Every (first, last) a row holds: from its year, month, day or day-of-year columns together, from each date column,
    and from any other cell that reads as a whole date in words or digits that are not a plain number."""
    norm = {re.sub(r"[^a-z0-9_]", "_", str(k).strip().casefold()): v for k, v in cells.items()}

    def num(k):
        v = norm.get(k)
        try:
            return int(float(str(v).strip())) if v is not None and str(v).strip() != "" else None
        except ValueError:
            return None
    out = []
    y = num("year") if "year" in norm else num("yr")
    mo = next((num(k) for k in ("month", "mon", "mo") if k in norm), None)
    day = next((num(k) for k in ("day", "dy", "dom") if k in norm), None)
    doy = next((num(k) for k in ("doy", "day_of_year", "dayofyear") if k in norm), None)
    with contextlib.suppress(ValueError, TypeError, OverflowError):
        if y and mo and day:
            d = dt.date(y, mo, day)
            out.append((d, d))
        elif y and mo:
            out.append(_month(y, mo))
        elif y and doy:
            d = dt.date(y, 1, 1) + dt.timedelta(days=doy - 1)
            out.append((d, d))
    composite = {"year", "yr", "month", "mon", "mo", "day", "dy", "dom", "doy", "day_of_year", "dayofyear"}
    for k, v in cells.items():
        kk = re.sub(r"[^a-z0-9_]", "_", str(k).strip().casefold())
        if out and kk in composite:
            continue
        got = read_date(v, k) if date_column(k) else (read_date(v) if isinstance(v, str) else None)
        if got:
            out.append(got)
    return out


def dated_rows(f: Path) -> dict | None:
    """The rows of a tabular data file and the dates each holds: {"rows", "dated": [(row, first, last)], "undated": [rows],
    "dated_columns": bool}. None for a file that is not tabular (other text is read by `past_cut_off`)."""
    import csv
    import io
    if stac_tool().is_parquet(f):  # a Parquet file is read by its date columns, every row, with DuckDB (stac.parquet_table)
        t = parquet_reading(f)
        return {"rows": t["rows"], "dated": [(i + 1, a_, b_) for i, (a_, b_, _n) in enumerate(t["dated"])],
                "undated": range(1, t["undated"] + 1), "dated_columns": True, "parquet": True}
    try:
        text = f.read_text(errors="replace")
    except OSError:
        return None
    rows = []
    if f.suffix.lower() == ".json":
        try:
            obj = json.loads(text)
        except ValueError:
            return None
        dated_keys = [False]

        def walk(o):
            if isinstance(o, list) and o and all(isinstance(x, dict) for x in o):
                rows.extend(o)
                dated_keys[0] = dated_keys[0] or any(date_column(k) for x in o for k in x)
                for x in o:
                    for v in x.values():
                        walk(v)
            elif isinstance(o, list) and o and all(isinstance(x, list) for x in o):
                rows.extend({str(i): c for i, c in enumerate(x)} for x in o)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
            elif isinstance(o, dict):
                keyed = [k for k, v in o.items() if isinstance(v, (dict, list)) and read_date(str(k))]
                if len(keyed) >= 2 or (keyed and len(o) == len(keyed)):  # rows kept under their dates: the keys are the dates
                    rows.extend({"date": k} for k in keyed)
                for v in o.values():
                    walk(v)
        walk(obj)
        if not rows:
            return None
        return _rows_report(rows, dated_keys[0])
    if f.suffix.lower() not in (".csv", ".tsv", ".txt", ".dat", ".psv", "") or "\x00" in text[:4096]:
        return None
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if len(lines) < 2:
        return None
    try:
        dialect = csv.Sniffer().sniff("\n".join(lines[:20]), delimiters=",\t;|")
    except csv.Error:
        if f.suffix.lower() not in (".csv", ".tsv"):
            return None
        dialect = csv.excel_tab if f.suffix.lower() == ".tsv" else csv.excel
    table = list(csv.reader(io.StringIO("\n".join(lines)), dialect))
    width = max(len(r) for r in table)
    if width < 2 and f.suffix.lower() not in (".csv", ".tsv"):
        return None
    head = table[0]
    header = any(c.strip() and not re.fullmatch(r"[+-]?\d+(\.\d+)?([eE][+-]?\d+)?", c.strip()) and read_date(c) is None for c in head)
    names = [c.strip() or str(i) for i, c in enumerate(head)] if header else [str(i) for i in range(width)]
    body = table[1:] if header else table
    rows = [{names[i] if i < len(names) else str(i): c for i, c in enumerate(r)} for r in body]
    return _rows_report(rows, header and any(date_column(n) for n in names))


def _rows_report(rows: list, dated_columns: bool) -> dict:
    out = {"rows": len(rows), "dated": [], "undated": [], "dated_columns": bool(dated_columns)}
    for i, r in enumerate(rows):
        got = _row_date(r)
        if got:
            out["dated"].append((i + 1, min(a for a, _b in got), max(b for _a, b in got)))
        else:
            out["undated"].append(i + 1)
    return out


def release_problems_in_file(f: Path, cut: str) -> tuple:
    """(the dates past the cut-off, the rows it cannot date) of one file, read row by row where it is tabular. Rows it cannot
    date are counted only in a file that is dated data: some row dated, or a column named like a time."""
    rep = dated_rows(f)
    if rep is None:
        return past_cut_off_text(f, cut), []
    cutd = dt.date.fromisoformat(cut) if cut else dt.date.min
    later = sorted({span_words(a, b) for _i, a, b in rep["dated"] if b > cutd})
    if rep.get("parquet"):  # the rest of a Parquet file, read as text, and its whole numbers read as dates (A5-02)
        t = parquet_reading(f)
        later = sorted(set(later) | set(past_cut_off("\n".join(t.get("texts") or []), cut))
                       | {d.isoformat() for vals in (t.get("integers") or {}).values() for v in vals for d in integer_dates(int(v)) if d > cutd})
    undated = rep["undated"] if (rep["dated"] or rep["dated_columns"]) else []
    return later, undated


def past_cut_off_text(f: Path, cut: str) -> list:
    try:
        text = f.read_text(errors="replace")
    except OSError:
        return []
    out = set(past_cut_off(text, cut))
    import unicodedata
    norm = unicodedata.normalize("NFKC", text).translate(HYPHENS)
    for m in re.finditer(rf"(?<![0-9A-Za-z]){MONTH_NAME}[\s,.-]*(\d{{4}})(?!\d)", norm, re.I):
        with contextlib.suppress(ValueError):
            first, _last = _month(int(m.group(2)), MONTHS.index(m.group(1)[:3].lower()) + 1)
            if first.isoformat() > cut:
                out.add(first.isoformat()[:7])
    for m in re.finditer(r"(?<![0-9A-Za-z])(\d{4})-(\d{3})(?![0-9])", norm):
        with contextlib.suppress(ValueError):
            d = dt.date(int(m.group(1)), 1, 1) + dt.timedelta(days=int(m.group(2)) - 1)
            if 1 <= int(m.group(2)) <= 366 and d.isoformat() > cut:
                out.add(d.isoformat())
    return sorted(out)


def past_cut_off_in_json(obj, cut: str, keys: set) -> list:
    """The same, read the way the sandbox reads a JSON data file: a time under a declared time key anywhere, or under any key
    inside a list of rows, is a time of the data; a single date at the top of the file (when it was retrieved) is not."""
    out = set()

    def walk(o, key=None, in_rows=False):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, (dict, list)) and len(o) > 1:  # rows kept under their times: the keys are the times
                    out.update(past_cut_off(str(k).strip()[:64], cut))
                walk(v, k, in_rows)
        elif isinstance(o, list):
            for v in o:
                walk(v, key, True)
        elif isinstance(o, (int, float)) and not isinstance(o, bool) and key is not None and str(key).casefold() in keys:
            d = date_of_a_number(o)
            if d and d.isoformat() > cut:
                out.add(d.isoformat())
        elif isinstance(o, str) and key is not None and (str(key).casefold() in keys or in_rows):
            out.update(past_cut_off(o.strip()[:64], cut))
    walk(obj)
    return sorted(out)


def past_cut_off_in_file(f: Path, cut: str, keys: set) -> list:
    """The dates past a release's cut-off that a file holds, row by row where it is tabular (`release_problems_in_file`),
    together with what the JSON reading of time keys finds; a row it cannot date is reported as such."""
    later, undated = release_problems_in_file(f, cut)
    out = set(later)
    if f.suffix.lower() == ".json":
        with contextlib.suppress(OSError, ValueError):
            out.update(past_cut_off_in_json(json.loads(f.read_text(errors="replace")), cut, keys))
    return sorted(out) + ([f"{len(undated)} row(s) with no date the tool can read (row {', '.join(map(str, undated[:3]))})"] if undated else [])


def bound_files(places: list) -> list:
    """Every file in the declared places of working data, as it stands: (the file, its sha256), files of folders included."""
    out = []
    for q in places:
        q = Path(q)
        if q.is_file():
            out.append((q.resolve(), sf.sha_file(q)))
        elif q.is_dir():
            for base, dirs, files in os.walk(q):
                dirs.sort()
                out += [((Path(base) / n).resolve(), sf.sha_file(Path(base) / n)) for n in sorted(files) if (Path(base) / n).is_file()]
    return out


def cut_off_problems(x: "Exploration", sa: dict, files: dict) -> list:
    """Why an analysis may not be given these files under a release held out: the release binds the data as it stood at the
    start. A working file whose checksum changed, or that was not there at the start, may hold the release; so may any
    file that holds a date or a month past the cut-off. Each is refused before anything runs."""
    out = stac_problems(x, sa, files)
    cut = sa.get("cut_off")
    if not cut:
        return out
    bound = {str(Path(os.path.normpath(x.d / b["path"])).resolve()): b["sha256"] for b in sa.get("bound") or []}
    places = working_places(x)
    for tok, f in files.items():
        real = f.resolve()
        if any(real == q or real.is_relative_to(q) for q in places) and not real.is_relative_to(x.d):
            if str(real) not in bound:
                out.append(f"`{tok}` was not in the working data when the exploratory study started, and a release held out after "
                           f"{cut} may be in it")
            elif sf.sha_file(real) != bound[str(real)]:
                out.append(f"`{tok}` has changed since the exploratory study started (its sha256 is not the one bound at the start): the "
                           f"release held out after {cut} may have arrived in it")
        later, undated = release_problems_in_file(real, cut)
        if real.suffix.lower() == ".json":
            with contextlib.suppress(OSError, ValueError):
                later = sorted(set(later) | set(past_cut_off_in_json(json.loads(real.read_text(errors="replace")), cut,
                                                                      {k.casefold() for k in sa.get("time_keys") or TIME_KEYS})))
        if later:
            out.append(f"`{tok}` holds a date past the cut-off of the release held out ({cut}): {', '.join(later[:3])}"
                       + (f", and {len(later) - 3} more" if len(later) > 3 else ""))
        if undated:
            out.append(f"`{tok}` is dated data with {len(undated)} row(s) whose date the tool cannot read (row "
                       f"{', '.join(map(str, undated[:3]))}): under a release held out after {cut}, a row the tool cannot date may be a "
                       "row of the release, so the file is not given to an analysis")
    return out


def stac_problems(x: "Exploration", sa: dict, files: dict) -> list:
    """Under held-out data proposed from a STAC description, the files an analysis is given are checked against the Items bound at the
    start, by checksum: no file may be the file of a held-out Item, wherever it sits (a copy in the exploratory study too), and a
    file from the declared working data must be the file of a working Item. A file whose checksum no Item names was not in the
    description, and may be anything."""
    bound = sa.get("stac") or {}
    if not bound:
        return []
    fresh, working, places, out = bound.get("held_out_items") or {}, bound.get("working") or {}, working_places(x), []
    for tok, f in files.items():
        sha = sf.sha_file(f)
        real = f.resolve()
        if sha in fresh:
            out.append(f"`{tok}` is, by its checksum, the file of the held-out Item {fresh[sha]} of the collection {bound.get('collection')}")
        elif (any(real == q or real.is_relative_to(q) for q in places) and not real.is_relative_to(x.d)
              and not (tok == next(iter(files)) and str(tok).endswith(".py")) and sha not in working):
            out.append(f"`{tok}` is in the declared working data and is not, by its checksum, the file of any working Item of the collection "
                       f"{bound.get('collection')} bound at the start: the sandbox lets an analysis read the Items it was told of, and no other file")
    return out


def tokens_of(sa: dict) -> list:
    return [str(x) for x in (sa.get("sites") or []) + (sa.get("releases") or []) if str(x).strip()]


def bare_forms(site: str) -> list:
    """The other ways people write a site: the number without the agency in front, and without its leading zeros."""
    m = ID_PREFIX.match(site)
    bare = site[m.end():] if m else ""
    if len(bare) < 4 or not any(c.isdigit() for c in bare):
        return []
    out = [bare.casefold()]
    if bare.isdigit() and len(bare.lstrip("0")) >= 4 and bare.lstrip("0") != bare:
        out.append(bare.lstrip("0"))
    return out


def names_token(low: str, tok: str, sa: dict) -> bool:
    """Does a piece of text (already in lower case) name a held-out site or release, in any form people write it?"""
    if tok.casefold() in low:
        return True
    if tok in [str(s) for s in sa.get("sites") or []]:
        return any(re.search(r"(?<![0-9a-z])" + re.escape(b) + r"(?![0-9a-z])", low) for b in bare_forms(tok))
    return False


# A line of an analysis's own file that holds a number or a date which is not data (a seed, a version, the date of a release in a comment)
# says so with this marker, in a comment on that line (factory version 0.47.0). The date check skips that line only; the names of
# held-out sites, releases and paths are still checked on it; the analysis records each marked line; and nothing an analysis prints or
# writes is ever skipped. It is a declaration, kept in the record, and not a hole: a date computed in a script was never caught.
NOT_A_DATE = "sandbox: not a date"
NOT_A_DATE_HINT = (f"if that line is not data (a seed, a version, a date in a comment), end it with the comment `# {NOT_A_DATE}`: the "
                   "date check then skips that line, and the analysis records it")


def not_a_date_lines(text: str) -> list:
    """The numbers (from 1) of the lines that carry the marker in a comment."""
    return [i for i, ln in enumerate(str(text).splitlines(), 1) if re.search(r"#[^\n]*" + re.escape(NOT_A_DATE), ln)]


def text_problems(text: str, sa: dict, what: str, marked: bool = False) -> list:
    """Why a piece of text (a word of a command, a script, a text file) crosses the sandbox. With `marked` (an analysis's own file), the
    lines that carry the marker are skipped by the date check, and a refusal of a date says how to mark a line."""
    p, low = [], text.casefold()
    for tok in tokens_of(sa):
        if names_token(low, tok, sa):
            p.append(f"{what} names `{tok}`, which was held out")
    for path in sa.get("paths") or []:
        if str(path).casefold() in low or Path(path).name.casefold() in low:
            p.append(f"{what} names the held-out path `{path}`")
    skip = set(not_a_date_lines(text)) if marked else set()
    dated = "\n".join("" if i in skip else ln for i, ln in enumerate(text.splitlines(), 1)) if skip else text
    inside = sorted({d.isoformat() for d in dates_in(dated) if in_any(d, sa)})
    if inside:
        p.append(f"{what} names a date inside the held-out window ({', '.join(inside[:3])}"
                 + (f", and {len(inside) - 3} more" if len(inside) > 3 else "") + ")" + (f"; {NOT_A_DATE_HINT}" if marked else ""))
    return p


def json_problems(obj, sa: dict, what: str) -> list:
    """Why a JSON data file crosses the sandbox: its declared window, the values under the time keys, or a
    held-out site or release among its values. Other dates in it (when it was retrieved) are not data."""
    keys = {k.casefold() for k in sa.get("time_keys") or TIME_KEYS}
    toks = {t.casefold(): t for t in tokens_of(sa)}
    windows, hits, named = windows_of(sa), [], set()

    def walk(o, key=None, in_rows=False):
        if isinstance(o, dict):
            if windows and set(o) >= {"start", "end"} and sf.window_of({"start": o["start"], "end": o["end"]}):
                if key is None or str(key).casefold() == "window":
                    if any(sf.windows_overlap({"start": o["start"], "end": o["end"]}, core(w)) for w in windows):
                        hits.append(f"its window {o['start']} to {o['end']}")
            for k, v in o.items():
                if windows and isinstance(v, (dict, list)) and len(o) > 1:  # rows kept under their times: the keys are the times
                    for d in dates_in(str(k).strip()[:64]):
                        if in_any(d, sa):
                            hits.append(d.isoformat())
                walk(v, k, in_rows)
        elif isinstance(o, list):
            for v in o:
                walk(v, key, True)
        elif isinstance(o, bool):
            pass
        elif isinstance(o, (int, float)):  # a site kept as a number has lost its agency and its leading zeros
            for t in toks.values():
                if isinstance(o, int) and str(o) in bare_forms(t) and t in [str(s) for s in sa.get("sites") or []]:
                    named.add(t)
            if windows and key is not None and str(key).casefold() in keys:  # a time kept as a number, under a time key
                d = date_of_a_number(o)
                if d and in_any(d, sa):
                    hits.append(d.isoformat())
        elif isinstance(o, str):
            if o.casefold() in toks:
                named.add(toks[o.casefold()])
            elif len(o) <= 200:
                for t in toks.values():
                    if t in [str(s) for s in sa.get("sites") or []] and names_token(o.casefold(), t, sa):
                        named.add(t)
            # a date under a declared time key anywhere, or under any key inside a list of rows, is a time of the data;
            # a single date at the top of the file (when it was retrieved) is not
            if windows and key is not None and (str(key).casefold() in keys or in_rows):
                for d in dates_in(o.strip()[:64]):
                    if in_any(d, sa):
                        hits.append(d.isoformat())
    walk(obj)
    p = [f"{what} holds `{t}`, which was held out" for t in sorted(named)]
    if hits:
        p.append(f"{what} holds data inside the held-out window ({len(hits)} value(s), the first {hits[0]})")
    return p


def stac_tool():
    """tools/stac.py, by its path: the reading of a Parquet file (with DuckDB, in this process) and of STAC."""
    return sys.modules.get("stac") or _load("stac", HERE / "stac.py")


PARQUET_READ = {}  # (the file, its sha256) -> what the sandbox read of it, so that one analysis reads each file once


def parquet_reading(f: Path) -> dict:
    key = (str(Path(f).resolve()), sf.sha_file(f))
    if key not in PARQUET_READ:
        PARQUET_READ[key] = stac_tool().parquet_table(Path(f), date_column, read_date)
    return PARQUET_READ[key]


EPOCH = dt.date(1970, 1, 1)
EPOCH_UNITS = (("days", 1), ("seconds", 86400), ("milliseconds", 86400 * 10**3), ("microseconds", 86400 * 10**6), ("nanoseconds", 86400 * 10**9))


def integer_dates(v: int) -> list:
    """Every day a whole number could stand for when it is a date written as a number: days, seconds, milliseconds,
    microseconds or nanoseconds since 1970, or YYYYMMDD. Only days from 1900 up to a year from today are kept; a number that
    is a measured value may read as a date too, and the sandbox then refuses it (A5-02)."""
    out, top = [], dt.date.today() + dt.timedelta(days=366)
    for _unit, per in EPOCH_UNITS:
        with contextlib.suppress(OverflowError, ValueError):
            d = EPOCH + dt.timedelta(days=v // per)
            if dt.date(1900, 1, 1) <= d <= top:
                out.append(d)
    if 19000101 <= v <= 22001231:
        with contextlib.suppress(ValueError):
            out.append(dt.date(v // 10000, v // 100 % 100, v % 100))
    return out


def parquet_more_problems(t: dict, sa: dict, shown: str) -> list:
    """What the sandbox finds in a Parquet file beyond its date columns and its text columns: a window date or a held-out name
    anywhere in its other columns, at any depth, in its column names or its footer, read as text; and a whole number anywhere,
    not typed as a date, that reads as a date inside the window (see `integer_dates`)."""
    out = [q.replace(f"`{shown}` (read as text)", f"`{shown}`") for q in text_problems("\n".join(t.get("texts") or []), sa, f"`{shown}` (read as text)")]
    for col, vals in sorted((t.get("integers") or {}).items()):
        hits = sorted({d for v in vals for d in integer_dates(int(v)) if in_any(d, sa)})
        if hits:
            out.append(f"`{shown}` holds whole numbers in its column `{col}` that read as dates inside the held-out window (the first "
                       f"{hits[0].isoformat()}): a date written as a number (days or seconds since 1970, or YYYYMMDD) is a date")
    return out


def parquet_problems(f: Path, sa: dict, shown: str, written: bool = False) -> list:
    """Why a Parquet file crosses the sandbox, read with DuckDB in this process: the row-group statistics of its date columns
    first (a quick check), then every row's date in full (the confirmation), against the held-out window; the text of its
    text columns against held-out sites and releases. A file an analysis is given must have every row dated: a row the sandbox
    cannot date may be a row it must not see. (The cut-off of a release is read the same way, in `cut_off_problems`.)"""
    try:
        t = parquet_reading(f)
    except Refused as r:
        return [f"`{shown}` is a Parquet file the sandbox could not read ({r}), so it is not given to an analysis"]
    out, windows = [], windows_of(sa)
    if not written:
        if not t["date_columns"]:
            out.append(f"`{shown}` is a Parquet file with no date column (none typed as a date or a time, none named like one): the sandbox "
                       "lets a Parquet file into an analysis only by reading the date of every row")
        elif t["undated"]:
            out.append(f"`{shown}` has {t['undated']} row(s) whose date the sandbox cannot read: a row it cannot date may be held-out data")

    def meets(a_, b_):
        return any(sf.windows_overlap({"start": a_.isoformat(), "end": b_.isoformat()}, core(w)) for w in windows)
    quick = []
    for g in t["row_groups"]:
        lo, hi = read_date(g["min"], g["column"]), read_date(g["max"], g["column"])
        if lo and hi and meets(lo[0], hi[1]):
            quick.append(g)
    inside = sum(n for a_, b_, n in t["dated"] if meets(a_, b_))
    if inside:
        out.append(f"`{shown}` holds {inside} row(s) dated inside the held-out window"
                   + (" (the row-group statistics showed it before the full read confirmed it)" if quick else ""))
    else:
        # A6-20: the statistics refuse on their own. A row group's least or greatest value is a value the column holds; one inside
        # the window that the full read did not find is a disagreement between two readings of one file, and the file is refused.
        seen = [g for g in t["row_groups"] for v in (g["min"], g["max"]) for d in [read_date(v, g["column"])] if d and meets(d[0], d[1])]
        if seen:
            out.append(f"`{shown}`: the row-group statistics of its column `{seen[0]['column']}` hold a value inside the held-out window "
                       "that the full read of every row did not find; two readings of one file that disagree refuse it")
    toks = tokens_of(sa)
    for col, vals in sorted(t["text"].items()):
        hit = next((tok for v in vals for tok in toks if names_token(str(v).casefold(), tok, sa)), None)
        if hit:
            out.append(f"`{shown}` holds `{hit}`, which was held out, in its column `{col}`")
    out += [q for q in parquet_more_problems(t, sa, shown) if q not in out]
    return out


def place_working(src: Path, dest: Path, sha: str | None = None, data: bool = True) -> dict | None:
    """Put a file an analysis is given into its scratch folder. A Parquet file (data, not the script) is never copied byte for byte: the
    tool writes a new Parquet file from the values of the columns the file's schema declares, after the sandbox read the file it is
    written from (by checksum), so no byte the sandbox did not read reaches the analysis (A7-07); what was written is returned. Any other
    file is copied, and must be the file the sandbox read, by checksum; None is returned."""
    if data and stac_tool().is_parquet(src):
        return stac_tool().parquet_copy(src, dest, sha)
    shutil.copyfile(src, dest)
    if sha and sf.sha_file(dest) != sha:  # the copy the script gets is the file the sandbox read, by checksum
        raise Refused(f"`{src.name}` changed between the sandbox's reading of it and its copy into the analysis's folder; nothing was run")
    return None


def parquet_in_words(f: Path) -> dict:
    """What the sandbox read of a Parquet file, for the output record: its checksum, rows, date columns, first and last day."""
    t = parquet_reading(f)
    return {"sha256": t["sha256"], "rows": t["rows"], "date_columns": t["date_columns"], "row_groups_read": len(t["row_groups"]),
            "first": min((a_ for a_, _b, _n in t["dated"]), default=None).isoformat() if t["dated"] else None,
            "last": max((b_ for _a, b_, _n in t["dated"]), default=None).isoformat() if t["dated"] else None,
            "undated_rows": t["undated"], "read_with": "DuckDB in the tool's process: row-group statistics, then every row"}


def file_problems(f: Path, sa: dict, shown: str, figure: bool = False, written: bool = False) -> list:
    """Read one existing file the way the sandbox reads it."""
    for path in sa.get("paths") or []:
        if f.resolve() == Path(path).resolve() or f.resolve().is_relative_to(Path(path).resolve()):
            return [f"`{shown}` is a held-out path"]
    if f.suffix.lower() == ".parquet" or stac_tool().is_parquet(f):
        if not stac_tool().is_parquet(f):
            return [f"`{shown}` is named like a Parquet file and is not one, so the sandbox cannot read it"]
        return parquet_problems(f, sa, shown, written)
    try:
        raw = f.read_bytes()
    except OSError:
        return []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        if figure and f.suffix.lower() in FIGURES:
            return []  # a picture an analysis drew: the sandbox cannot read it, and the output record keeps it by checksum
        return [f"`{shown}` is not text, so the sandbox cannot read it: an analysis names text files (JSON, CSV, scripts)"]
    if f.suffix.lower() == ".json":
        try:
            return json_problems(json.loads(text), sa, f"`{shown}`")
        except ValueError:
            pass
    return text_problems(text, sa, f"`{shown}`", marked=not written)


def held_out_located(sa: dict, x) -> dict:
    """The held-out block with its paths where they are now (factory version 0.60.1, after the review): a path recorded from the exploratory
    study's folder (`paths_from_exploration`) read from that folder, so a copy or a clone guards its own held-out data and never another
    repository's; an absolute path in a log written before keeps today's reading."""
    rel = [str(Path(os.path.normpath(Path(x.d).resolve() / q))) for q in sa.get("paths_from_exploration") or []]
    return {**sa, "paths": list(sa.get("paths") or []) + rel} if rel else sa


def held_out_present(sa: dict) -> list:
    return [str(p) for p in sa.get("paths") or [] if Path(p).exists()]


record_lines = common.json_lines  # one mapping per line; a line that does not parse is kept as unreadable


def did_the_work(ev: list) -> set:
    return {e["actor"].casefold() for e in ev if e["kind"] not in NOT_THE_WORK}


def last(ev: list, kind: str):
    return next((e for e in reversed(ev) if e["kind"] == kind), None)


def sandbox_counts(ev: list) -> dict:
    """How many analyses ran with the kernel sandbox applied and tried, and how many in a scratch folder only."""
    runs = [(e["data"].get("ran_in") or {}).get("confined") for e in ev if e["kind"] == "analysis.run"]
    return {"with_the_kernel_sandbox": runs.count(CONFINED_BY_THE_KERNEL), "in_a_scratch_folder_only": len(runs) - runs.count(CONFINED_BY_THE_KERNEL)}


def preliminary_result_on_file(ev: list):
    """The event that says what preliminary-result.json and preliminary-result.md are now: the latest preliminary result, or the latest correction of its wording."""
    return next((e for e in reversed(ev) if e["kind"] in ("preliminary-result.recorded", "preliminary-result.corrected")), None)


def reviewed(ev: list) -> bool:
    """Has a review agent looked at the latest preliminary result?"""
    preliminary_result = last(ev, "preliminary-result.recorded")
    return bool(preliminary_result) and any(e["kind"] == "review.verdict" and e["seq"] > preliminary_result["seq"] for e in ev)


def review_stands(ev: list) -> bool:
    """Has a review agent looked at the preliminary result as it stands now? A new version and a correction of wording both
    come after the review that went before them: the review covers the words the reviewer saw and no others, except
    that a correction taking a minor point the standing review named keeps that review standing."""
    now = preliminary_result_on_file(ev)
    if not now:
        return False
    if any(e["kind"] == "review.verdict" and e["seq"] > now["seq"] for e in ev):
        return True
    # a correction that took a minor point of the review that stood keeps that review standing (the tool checked it stood then)
    return now["kind"] == "preliminary-result.corrected" and bool(now["data"].get("minor"))


def reviewers(ev: list, before: int) -> dict:
    """Who was named as a reviewer of this exploratory study before a given point of the log, and by whom."""
    return {e["data"]["reviewer"].casefold(): e["actor"] for e in ev if e["kind"] == "reviewer.named" and e["seq"] < before}


def listed_not_read(ev: list) -> list:
    """Pages `known` listed that no `read` has recorded, by checksum."""
    read = {e["data"]["sha256"] for e in ev if e["kind"] == "knowledge.read"}
    out = []
    for e in ev:
        if e["kind"] == "knowledge.listed":
            for c in e["data"]["concepts"]:
                if c["sha256"] not in read and c["path"] not in out:
                    out.append(c["path"])
    return out


def order_of(ev: list) -> dict:
    """The order in which analyses, choices, preliminary results and reviews were written into the log. The log cannot say when a choice
    was made, only when it was written down; this sets each choice beside the analyses that had already run."""
    steps, analyses, per_choice = [], 0, {}
    for e in ev:
        k, d = e["kind"], e["data"]
        if k == "analysis.run":
            analyses += 1
            steps.append(("analysis", d["id"]))
        elif k == "choice.recorded":
            prev = next((s[1] for s in reversed(steps) if s[0] == "analysis"), None)
            per_choice[d["id"]] = {"after_analyses": analyses, "after": prev, "at": e["at"]}
            steps.append(("choice", d["id"]))
        elif k == "preliminary-result.recorded":
            steps.append(("preliminary-result", f"preliminary result version {d['version']}"))
        elif k == "review.verdict":
            steps.append(("review", f"REVIEW-{d['n']:03d}"))
    runs = []
    for kind, name in steps:
        if runs and runs[-1][0] == kind and kind in ("analysis", "choice"):
            runs[-1][2] = name
            runs[-1][3] += 1
        else:
            runs.append([kind, name, name, 1])
    words = [first if n == 1 else f"{first} to {end_} ({n} {kind}s)" if kind == "analysis" else f"{first} to {end_}"
             for kind, first, end_, n in runs]
    late = [c for c, v in per_choice.items() if v["after_analyses"] > 0]
    return {"sequence": words, "choices": per_choice, "choices_recorded_after_analyses": len(late), "choices_in_all": len(per_choice)}


def breached(ev: list) -> list:
    return [e for e in ev if e["kind"] == "held-out.reached"]

def count(ev: list, kind: str) -> int:
    return sum(1 for e in ev if e["kind"] == kind)
