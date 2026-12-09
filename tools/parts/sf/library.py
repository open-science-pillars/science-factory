# Part of tools/sf.py: the library (factory version 0.53.0, round 2 of the owner's decision 29). Not a tool and not a module of its own:
# sf.py runs this file from its source text in its own globals at the place it stood (`_part("library")`), so every name here is the tool's.
#
# Two scopes. Your library is in your own folder of the factory (~/.science-factory/library/, or SCIENCE_FACTORY_HOME's), where full
# texts stay on your machine. Each study's library is studies/STUDY-n/library.yaml: each work's DOI (or another stable id for
# unpublished work), its title, authors and year, its origin, the passages relied on with their location and checksum, its role (one
# of six, who proposed it and whether the scientist confirmed it), and its retraction status with the date checked. A repository holds
# metadata and short located passages, never a full text. `sf.py library add` is the only way in; the file carries the checksum the
# tool wrote, so an edit by hand is seen. A plan's `published` list and a paper draft's citations name entries of the study's library.
# The roles and what each must say are in docs/LIBRARY.md.
#
# Seeding (factory version 0.55.0, round 4 of decision 29): `library seed` adds one of the scientist's own works to your library, marked
# as their own, its full text kept there; `library candidate` records a claim, a method or a dataset the work holds, each linked to its
# located passage; `library confirm` records the scientist's word that a candidate is right (told the agent). A confirmed dataset becomes
# working data, already analysed, on the record the held-out tool reads (studies/held-out-proposals.jsonl), so a hold-out that overlaps
# it is refused there. A confirmed claim can start an exploratory study or a study (`--from-own-claim`), which then says so throughout.

import unicodedata  # noqa: E402
import urllib.error  # noqa: E402
import urllib.request  # noqa: E402

LIBRARY_FILE = "library.yaml"
LIBRARY_SCHEMA = "science-factory/library/v1"
# The six roles: where a work goes in a paper, and what must be said of it (docs/LIBRARY.md has the same table).
LIBRARY_ROLES = {
    "method": ("Methods", "what was taken, and what this study changed"),
    "data": ("Data, and a data citation with its DOI", "the product, its version and its release date"),
    "comparison": ("a Results figure and the Discussion", "their number with its uncertainty beside ours, and why they might differ"),
    "context": ("the Introduction", "the question and the debate"),
    "contradicts": ("the Discussion, required", "why the results differ; never left out"),
    "background": ("the Introduction, briefly, or not cited", "nothing required"),
}
RELIED_ON = ("method", "data", "comparison")  # a work the analysis relied on: it must appear in the paper
ORIGINS = {"found": "found by the agent", "added": "added by the scientist", "seeded": "seeded from the scientist's own work"}
# after the review of 0.57.0 (M2): how much of a work was read by whoever found it, kept in the entry (`found.read`) and counted in the notes
# for the authors, the referee's task and the Use of AI statement
READ_KINDS = ("full text", "abstract", "excerpt", "the dataset's page")
READ_AS = {"full text": "in full", "abstract": "as an abstract", "excerpt": "as an excerpt", "the dataset's page": "on the dataset's page"}
OWN_WORDS = "the scientist's own work"  # how a seeded work is marked, in your library and in a study's
CANDIDATE_KINDS = {"claim": "a claim the work makes", "method": "a method the work used, with its code where there is any",
                   "dataset": "a dataset the work used: its product, version or release, period and region"}
ANALYSED_KIND = "working-data.already-analysed"  # a confirmed dataset of a seeded work, on the record tools/held_out.py reads
HELD_OUT_RECORD = "held-out-proposals.jsonl"  # that record, beside the studies (held_out.py's RECORD)
OWN_CLAIM_HEAD = "**Started from your own claim.**"  # the tool's paragraph in the request of a question that tests the scientist's own claim
OWN_CLAIM_LINE = "**Your own claim.**"  # the tool's line on the result page of such a study
BIAS_WORDS = "confirmation bias"  # what a review or a referee's report of such a study must speak to
WITHDRAWN_KIND = "working-data.already-analysed.withdrawn"  # a confirmed dataset the scientist took back (held_out.py's WITHDRAWN)
BIAS_LINE = re.compile(r"(?im)^[ \t>*_-]*confirmation[ -]bias[*_]*\s*:[*_]*[ \t]*(.*)$")  # the review's own line on it
BIAS_LINE_WORDS = 15  # of the reviewer's own words, the tool's phrases taken out
TOOL_BIAS_PHRASES = ("testing your own claim invites confirmation bias", "a test of one's own claim invites confirmation bias",
                     "choices that favour the claim", "a hold-out the claim's work saw", "a reading kinder to it than the record allows",
                     "a reading kinder to the claim than the record allows", "the reviewer was told it is yours and asked to look for it",
                     "the reviewer and the referee are told the claim is yours and asked to look for it")
PASSAGE_WORDS, PASSAGE_CHARS = 60, 400  # a passage is short: a repository holds located passages, never a full text
WORK_WORDS = 300  # and the passages of one work add up to a fair quotation at most, never to the paper
SAYS_WORDS = 60  # what a plan says a work says, in a sentence or two
RETRACTED, NOT_RETRACTED, RETRACTION_NOT_CHECKED = "retracted", "not retracted", "not checked"
LIBRARY_EVENT = "library.written"  # every write of a study's library, in the study log, with the checksum of its entries
RETRACTION_KINDS = ("retraction", "withdrawal", "removal")  # Crossref's `updated-by` types that take a work back
DOI_FORM = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/\S+)$", re.I)
TEXT_SUFFIXES = (".txt", ".md", ".tex")
CROSSREF = "https://api.crossref.org/"
DOI_FETCH = None  # the self-test's stand-in for the network: a function (the path asked of Crossref) -> its JSON, or raising OSError


def your_library() -> Path:
    """Your library's folder: library/ in your own folder of the factory (the settings' `you` layer)."""
    return settings_tool().home_folder() / "library"


def word_count(text) -> int:
    """Words as runs of letters and digits: a join by hyphens or by an invisible character does not make one word of many."""
    return len(re.findall(r"\w+", str(text or "")))


def passage_sha(text: str) -> str:
    return sha_text(" ".join(str(text or "").split()))


def norm_doi(s) -> str | None:
    m = DOI_FORM.match(str(s or "").strip())
    return m.group(1).rstrip(".").lower() if m else None


def entries_sha(entries: list) -> str:
    return sha_text(json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


class Library:
    """One library file: the study's (studies/STUDY-n/library.yaml) or yours (library/library.yaml in your own folder). Every write
    of a study's library goes into the study log (`library.written`, with the checksum of its entries), so the file is held to the
    log: a change the log does not hold, a hand edit with its checksum worked out again included, is refused."""

    def __init__(self, path: Path, scope: str, study=None):
        self.path, self.scope, self.study = Path(path), scope, study

    @staticmethod
    def of_study(study_dir) -> "Library":
        return Library(Path(study_dir) / LIBRARY_FILE, "the study's", Study(study_dir))

    @staticmethod
    def yours() -> "Library":
        return Library(your_library() / LIBRARY_FILE, "your")

    def name(self) -> str:
        return f"{self.scope} library ({self.path})"

    def logged(self) -> dict | None:
        """The last write of this library the study log holds, or None."""
        if self.study is None or not self.study.log.is_file():
            return None
        return next((e for e in reversed(self.study.events()) if e["kind"] == LIBRARY_EVENT), None)

    def entries(self) -> list:
        """The entries, refused when the file is malformed, was edited by hand (its checksum is not the one the tool wrote), or, for a
        study, is not the library the study log last recorded."""
        last = self.logged()
        if not self.path.is_file():
            if last and last["data"].get("works"):
                raise Refused(f"{self.name()} is missing, and the study log records a library of {last['data']['works']} work(s): put it back as the tool wrote it")
            return []
        try:
            data = yaml.safe_load(self.path.read_text())
        except (OSError, yaml.YAMLError) as e:
            raise Refused(f"{self.name()} cannot be read as YAML ({' '.join(str(e).split())[:100]})")
        if not isinstance(data, dict) or data.get("schema") != LIBRARY_SCHEMA or not isinstance(data.get("entries"), list):
            raise Refused(f"{self.name()} is not a library the tool wrote (schema {LIBRARY_SCHEMA}, a list of entries)")
        if data.get("written") != entries_sha(data["entries"]):
            raise Refused(f"{self.name()} was edited by hand: its checksum is not the one the tool wrote. A library is written only "
                          "through `sf.py library` (add, role, passage, check); put back the file as the tool wrote it (git checkout) and use those")
        if self.study is not None and (last or {}).get("data", {}).get("entries_sha") != data["written"]:
            raise Refused(f"{self.name()} holds a change the study log does not: every change to a study's library goes through `sf.py "
                          "library`, which records it in the log. Put back the file as the tool last wrote it (git checkout) and make the change with the tool")
        return data["entries"]

    def save(self, entries: list, by: str, model: str | None, what: str) -> None:
        """Write the library; for a study, first record the write in the study log (who, what changed, the new checksum)."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        head = ("# The works this study uses, written by `uv run tools/sf.py library` only (docs/LIBRARY.md): metadata and short located\n"
                "# passages, never a full text. Every change is in the study log (library.written); a change the log does not hold is refused.\n"
                ) if self.study is not None else (
                "# Your library, written by `uv run tools/sf.py library` only (docs/LIBRARY.md). Full texts stay beside it, on this machine.\n")
        body = {"schema": LIBRARY_SCHEMA, "written": entries_sha(entries), "entries": entries}
        if self.study is not None:
            self.study.model = model
            self.study.append(by, LIBRARY_EVENT, {"entries_sha": body["written"], "works": len(entries), "what": what})
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(head + yaml.safe_dump(body, sort_keys=False, allow_unicode=True, width=120))
        os.replace(tmp, self.path)

    def find(self, key: str) -> dict | None:
        k = str(key or "").strip()
        doi = norm_doi(k)
        for e in self.entries():
            if e.get("id") == k or (doi and e.get("doi") == doi) or (e.get("stable_id") and e.get("stable_id") == k):
                return e
        return None


def library_sha(study) -> str | None:
    """The checksum of a study's library file as it stands, for a request to bind; None when there is none."""
    return sha_file(Path(study.d) / LIBRARY_FILE)


# ---- reading a DOI --------------------------------------------------------------------------------------------------------------
class NoSuchRecord(OSError):
    """Crossref answered, and holds no record of what was asked (HTTP 404): not the same as a network that could not be reached."""


NOT_AT_CROSSREF = "Crossref holds no record of this DOI"
DOI_ORG = "https://doi.org/api/handles/"  # the DOI system's own answer on whether a DOI is registered, whoever registered it
USER_AGENT = "science-factory-library/1 (sf.py library)"


def crossref_get(path: str) -> dict:
    """Crossref's answer to one path (works/<doi>, or a query), over https; raises NoSuchRecord when Crossref answers that it holds no such
    record (404), and any other OSError when it cannot be read: no network, or the host refused (after the review of 0.57.0, M1)."""
    try:
        if DOI_FETCH is not None:
            return DOI_FETCH(path)
        req = urllib.request.Request(CROSSREF + path, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise NoSuchRecord(NOT_AT_CROSSREF)
        raise OSError(" ".join(str(e).split())[:160])
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        raise OSError(" ".join(str(getattr(e, "reason", None) or e).split())[:160])


def doi_registered(doi: str):
    """Whether doi.org knows a DOI: True; False when it answers that no such DOI is registered; else, in words, why it could not be asked.
    Asked only when Crossref holds no record of the DOI: a dataset's DOI is usually registered with DataCite."""
    try:
        if DOI_FETCH is not None:
            ans = DOI_FETCH("doi.org:" + doi)
        else:
            req = urllib.request.Request(DOI_ORG + urllib.parse.quote(doi, safe="/:;()"), headers={"Accept": "application/json", "User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=10) as r:
                ans = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return False if e.code == 404 else " ".join(str(e).split())[:160]
    except (OSError, ValueError) as e:  # URLError and a timeout are OSErrors
        return " ".join(str(getattr(e, "reason", None) or e).split())[:160] or "no answer"
    code = ans.get("responseCode") if isinstance(ans, dict) else None
    return True if code == 1 else False if code == 100 else "its answer could not be read"


def same_family(a, b) -> bool:
    """Two family names (or team names) that are one: accents, capitals, spaces and hyphens apart (Müller and Muller)."""
    fold = lambda x: re.sub(r"[^a-z0-9]", "", "".join(c for c in unicodedata.normalize("NFKD", str(x or "")) if not unicodedata.combining(c)).lower())  # noqa: E731
    return bool(fold(a)) and fold(a) == fold(b)


def first_family(authors) -> str:
    """The family name of a work's first author as given (Family, Given), or a team's name whole."""
    return family_of((list(authors or []) or [""])[0])


def notices_of(doi: str, record: dict) -> list:
    """The notices that take a work back, from both places Crossref may give them: `updated-by` on the work's own record, and the
    records whose `update-to` names it (a query on `updates:<doi>`). Raises OSError when the query cannot be read: then nobody can
    tell, and the status is not checked, never not retracted."""
    found = [{"type": str(u.get("type")).lower(), "DOI": u.get("DOI")} for u in record.get("updated-by") or []
             if str(u.get("type") or "").lower() in RETRACTION_KINDS]
    ans = crossref_get(f"works?filter=updates:{urllib.parse.quote(doi, safe='/:;()')}&rows=50")
    for item in ((ans.get("message") or {}).get("items") or []) if isinstance(ans, dict) else []:
        for u in item.get("update-to") or []:
            if str(u.get("DOI") or "").lower() == doi and str(u.get("type") or "").lower() in RETRACTION_KINDS:
                found.append({"type": str(u["type"]).lower(), "DOI": item.get("DOI")})
    return found


def from_crossref(doc: dict, doi: str) -> dict:
    """What an entry takes from Crossref's record: the title, the authors (Family, Given), the year, the journal, volume and pages, and
    the retraction status from the notices (`notices_of`) or a title that says it is retracted; not checked when the notices cannot be read."""
    m = doc.get("message") if isinstance(doc, dict) and isinstance(doc.get("message"), dict) else doc
    if not isinstance(m, dict) or not m.get("title"):
        raise OSError("the record read for the DOI has no title")
    title = " ".join(str((m.get("title") or [""])[0]).split())
    authors = []
    for a in m.get("author") or []:
        if a.get("family"):
            authors.append(f"{a['family']}, {a['given']}" if a.get("given") else str(a["family"]))
        elif a.get("name"):
            authors.append(str(a["name"]))
    year = None
    for k in ("issued", "published-print", "published-online", "created"):
        parts = ((m.get(k) or {}).get("date-parts") or [[None]])[0]
        if parts and parts[0]:
            year = int(parts[0])
            break
    journal = " ".join(str((m.get("container-title") or [""])[0]).split()) or None
    pages = m.get("article-number") or m.get("page")
    where = " ".join(str(x) for x in [journal, m.get("volume"), pages] if x)
    try:
        notices = notices_of(doi, m)
        by_title = bool(re.match(r"(?i)\s*(retracted|withdrawn)\b", title))
        retraction = {"status": RETRACTED if notices or by_title else NOT_RETRACTED, "checked": now()[:10],
                      "how": "Crossref: " + (f"a {notices[0]['type']} notice, {notices[0]['DOI']}" if notices else
                                             "a title that says so" if by_title else "no notice that takes it back, on the record or updating it")}
    except OSError as e:
        retraction = {"status": RETRACTION_NOT_CHECKED, "checked": None, "how": f"the record was read, the notices that update it could not be ({e})"}
    return {"title": title, "authors": authors, "year": year, "where": where or None, "journal": journal,
            "volume": m.get("volume"), "number": m.get("issue"), "pages": pages, "retraction": retraction}


def read_doi(doi: str) -> tuple:
    """(what Crossref says, None) or (None, why it could not be read)."""
    try:
        return from_crossref(crossref_get(f"works/{urllib.parse.quote(doi, safe='/:;()')}"), doi), None
    except NoSuchRecord:
        return None, NOT_AT_CROSSREF
    except OSError as e:
        return None, str(e) or "no answer"


def retraction_words(e: dict) -> str:
    """A work's retraction status as a person reads it, always with how old it is."""
    r = e.get("retraction") or {}
    if r.get("status") in (RETRACTED, NOT_RETRACTED) and r.get("checked"):
        return f"{r['status']}, as last checked on {r['checked']}"
    return "retraction not checked" + (f" ({r.get('how')})" if r.get("how") else "")


def ask_retractions(lib: "Library", ids, by: str, model) -> tuple:
    """Ask each DOI of the library again (`ids` None for every work), record what Crossref says with the date, and return (the works
    that could not be asked, in words with how old their last check is). A work with no DOI cannot be asked."""
    entries, changed, unchecked = lib.entries(), [], []
    for e in entries:
        if ids is not None and e["id"] not in ids:
            continue
        if not e.get("doi"):
            unchecked.append(f"{e['id']}: no DOI to ask")
            continue
        meta, why = read_doi(e["doi"])
        if meta and meta["retraction"]["status"] != RETRACTION_NOT_CHECKED:
            if meta["retraction"] != e.get("retraction"):
                e["retraction"] = meta["retraction"]
                changed.append(e["id"])
        else:
            unchecked.append(f"{e['id']}: could not be asked now ({why or (meta or {}).get('retraction', {}).get('how')}); "
                             + retraction_words(e))
    if changed:
        lib.save(entries, by, model, "retraction asked again: " + ", ".join(changed))
    return unchecked


# ---- an entry -------------------------------------------------------------------------------------------------------------------
def entry_key(authors: list, year, taken: set) -> str:
    """The entry's id, which is its citation key: the first author's family name and the year (foster2011), a letter added on a clash."""
    fam = family_of((authors or ["work"])[0])  # an author without a comma, or in braces, is a team or an agency, named whole (0.57.0)
    plain = "".join(c for c in unicodedata.normalize("NFKD", fam) if not unicodedata.combining(c))  # Müller as muller
    base = (re.sub(r"[^a-z]", "", plain.lower()) or "work") + str(year or "")
    k, n = base, 0
    while k in taken:
        n += 1
        k = base + chr(96 + n)
    return k


def authors_of(given) -> list:
    """`--authors "Foster, Grant; Rahmstorf, Stefan"` as a list, each author as written."""
    return [" ".join(a.split()) for a in str(given or "").split(";") if a.strip()]


def full_text_of(e: dict) -> str | None:
    """The text of a work in your library, read from the file kept beside it: a text file, or a PDF through pdftotext where it is
    installed, read both with its layout kept and in reading order (factory version 0.59.0: on a page of two columns the layout runs each
    line across both, so a passage that passes a line end in one column was not found); None when your library holds no text of it."""
    mine = None
    try:
        mine = next((x for x in Library.yours().entries() if (e.get("doi") and x.get("doi") == e.get("doi"))
                     or (e.get("stable_id") and x.get("stable_id") == e.get("stable_id"))), None)
    except Refused:
        return None
    f = your_library() / str(((mine or {}).get("full_text") or {}).get("file") or "")
    if not mine or not f.is_file() or f == your_library():
        return None
    if f.suffix.lower() in TEXT_SUFFIXES:
        return f.read_text(errors="replace")
    if f.suffix.lower() == ".pdf" and shutil.which("pdftotext"):
        read = [subprocess.run(["pdftotext", *how, str(f), "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120) for how in (["-layout"], [])]
        return "\n\n".join(d.stdout for d in read if d.returncode == 0) or None
    return None


def in_text(passage: str, text: str) -> bool:
    squash = lambda s: " ".join(re.sub(r"-\s*\n\s*", "", s).split()).lower()  # noqa: E731 (a word broken at a line end is one word)
    return squash(passage) in squash(text)


def passage_problems(e: dict) -> list:
    """Each passage's checksum matches its text, and, when your library holds the work's text, the passage is in it."""
    p, text = [], None
    for n, x in enumerate(e.get("passages") or [], 1):
        if passage_sha(x.get("text")) != x.get("sha256"):
            p.append(f"{e['id']}: passage {n} ({x.get('at')}) does not match its checksum: its words were changed after the tool wrote them")
            continue
        if text is None:
            text = full_text_of(e) or ""
        if text and not in_text(x.get("text") or "", text):
            p.append(f"{e['id']}: passage {n} ({x.get('at')}) is not in the text of the work in your library: quote it as the work has it")
    return p


def retraction_problems(e: dict) -> list:
    r = e.get("retraction") or {}
    return [f"{e['id']}: the work is retracted ({r.get('how')}, checked {r.get('checked')}): a retracted work is not cited and not relied on"] \
        if r.get("status") == RETRACTED else []


ET_AL = ("others", "et al", "et al.")  # an author given as `others` stands for the authors a page did not show


def family_of(author) -> str:
    """How one author is cited: the family name (Family, Given); or a team or an agency whole: an author written without a comma
    (GISTEMP Team), or, when its name holds a comma, in braces ({National Academies of Sciences, Engineering, and Medicine})."""
    a = str(author or "").strip()
    return a[1:-1].strip() if a.startswith("{") and a.endswith("}") else (a.split(",")[0].strip() if "," in a else a)


def is_team(author) -> bool:
    a = str(author or "").strip()
    return (a.startswith("{") and a.endswith("}")) or ("," not in a and a.lower() not in ET_AL)


def who_of(e: dict) -> str:
    """How a work is cited: the family names, a team whole (factory version 0.57.0); three or more authors, or one or two with `others`
    after them (the page showed only the first), as the first et al. (after the review, L3)."""
    authors = [a for a in e.get("authors") or [] if str(a).strip()]
    fams = [family_of(a) for a in authors if str(a).strip().lower() not in ET_AL]
    if not fams:
        return e.get("title") or e["id"]
    if len(fams) > 2 or len(fams) < len(authors):
        return f"{fams[0]} et al."
    return fams[0] if len(fams) == 1 else f"{fams[0]} and {fams[1]}"


def cited_forms(e: dict, entries: list | None = None) -> tuple:
    """(in a sentence, in parentheses): Foster and Rahmstorf (2011), (Foster and Rahmstorf, 2011); three or more authors are the
    first with et al. When another work of the library is cited the same way, each takes a letter after its year (2011a, 2011b)."""
    who, year = who_of(e), str(e.get("year") or "n.d.")
    same = sorted(x["id"] for x in entries or [] if who_of(x) == who and str(x.get("year") or "n.d.") == year)
    if len(same) > 1 and e["id"] in same:
        year += chr(97 + same.index(e["id"]))
    return f"{who} ({year})", f"({who}, {year})"


def link_of(e: dict) -> str | None:
    return f"https://doi.org/{e.get('doi_as_given') or e['doi']}" if e.get("doi") else (e.get("stable_id") if re.match(r"https?://", str(e.get("stable_id") or "")) else None)


def origin_words(e: dict) -> str:
    """An entry's origin as a person reads it: found by the agent (with the scientist's confirmation beside it, when they confirmed a list
    the agent found), added by the scientist, or seeded from their own work."""
    o = e.get("origin") or {}
    c = o.get("confirmed") or {}
    return ORIGINS.get(o.get("kind"), "?") + (f", confirmed by {c.get('told_by')} ({c.get('standing')})" if c.get("told_by") else "")


def entry_line(e: dict, scope: str, entries: list | None = None) -> str:
    text, _ = cited_forms(e, entries)
    r = e.get("role") or {}
    role = ""
    if r:
        c = r.get("confirmed")
        role = f"; role {r.get('is')}, " + (f"confirmed (standing: {c.get('standing')}, by {c.get('told_by')})" if c else
                                             f"proposed by {(r.get('proposed') or {}).get('by')}, not confirmed")
    return (f"- {e['id']} ({scope}): {text}, {e.get('title')}. {link_of(e) or e.get('stable_id') or ''}; {origin_words(e)}"
            f"{role}; {len(e.get('passages') or [])} passage(s); {retraction_words(e)}"
            + (f"; your own work, {len(e.get('candidates') or [])} candidate(s), {sum(1 for c in e.get('candidates') or [] if c.get('confirmed'))} "
               "confirmed" if e.get("own") and "candidates" in e else "; your own work" if e.get("own") else ""))


# ---- the commands -------------------------------------------------------------------------------------------------------------
def library_scope(a) -> tuple:
    """(the library written, the Study or None): the study's when --study names one, else yours."""
    if getattr(a, "study", None):
        study = Study(a.study)
        if not study.log.is_file():
            raise Refused(f"{study.d} is not a started study (no study log): start it with `sf.py start`, then add to its library")
        return Library.of_study(study.d), study
    return Library.yours(), None


def actor_for_library(a, study) -> str | None:
    """The actor and its model checked as an event's would be; the model is returned for an agent."""
    Study.check_actor(a.by)
    if PLATFORM_ACTOR.fullmatch(a.by or ""):
        raise Refused("a library is written by human:<id> or agent:<id>")
    if str(a.by).startswith("agent:"):
        model = getattr(a, "model", None) or Study.default_model
        if not model:
            raise Refused(NO_MODEL)
        why = model_problem(model)
        if why:
            raise Refused(f"--model `{model}`: {why}")
        return model
    return None


def told_words(a) -> tuple:
    """(told_by, in_words) when the scientist's word is told to the agent; (None, None) when neither is given."""
    told_by, in_words = " ".join(str(getattr(a, "told_by", None) or "").split()), " ".join(str(getattr(a, "in_words", None) or "").split())
    if not told_by and not in_words:
        return None, None
    if not str(a.by).startswith("agent:"):
        raise Refused("`--told-by` and `--in-words` are the scientist's word told to the agent, which records it under agent:<its name>")
    if not told_by or re.match(r"(?i)(human|agent|platform):", told_by):
        raise Refused("`--told-by` is the scientist's name or login in words, as they gave it: it is shown as given and checked by nothing, so it is no actor's id")
    if len(in_words.split()) < 3:
        raise Refused("`--in-words` is what the scientist said, in their own words, as they said it")
    return told_by, in_words


def passages_given(a) -> list:
    at, text = list(getattr(a, "passage_at", None) or []), list(getattr(a, "passage", None) or [])
    if len(at) != len(text):
        raise Refused("each `--passage` has its `--passage-at` (the page or section it is on), in the same order")
    out = []
    for loc, t in zip(at, text):
        loc, t = " ".join(str(loc).split()), " ".join(str(t).split())
        if not loc or not t:
            raise Refused("a passage has its words and where it is (a page or a section)")
        if word_count(t) > PASSAGE_WORDS or len(t) > PASSAGE_CHARS:
            raise Refused(f"a passage is short: at most {PASSAGE_WORDS} words and {PASSAGE_CHARS} characters, located (this one has "
                          f"{word_count(t)} words, {len(t)} characters). A repository holds located passages, never a full text")
        out.append({"at": loc, "text": t, "sha256": passage_sha(t)})
    return out


def work_words_problem(passages: list) -> str | None:
    n = sum(word_count(x.get("text")) for x in passages)
    return (f"the passages of one work add up to at most {WORK_WORDS} words, a fair quotation (these would hold {n}): quote what the study "
            "relies on, never the paper") if n > WORK_WORDS else None


def inside(path: Path, folder) -> bool:
    try:
        return bool(folder) and Path(path).resolve().is_relative_to(Path(folder).resolve())
    except (OSError, ValueError):
        return False


def repository_of(study) -> Path | None:
    got = git("-C", str(study.d), "rev-parse", "--show-toplevel")
    return Path(got.stdout.strip()) if got is not None and got.returncode == 0 and got.stdout.strip() else None


def cmd_library(a) -> int:
    return {"add": library_add, "find": library_find, "seed": library_seed, "candidate": library_candidate, "confirm": library_confirm, "list": library_list,
            "show": library_show, "role": library_role, "passage": library_passage, "read": library_read, "check": library_check}[a.what](a)


def library_add(a, seeding: bool = False) -> int:
    """The one way in: a work by its DOI, or a file (a PDF or a text) for unpublished work, with its origin, its metadata read from the
    DOI where there is network (and where there is none, that it could not be), its passages and, in a study, its proposed role.
    `seeding` (from `library seed`): one of the scientist's own works, into your library, with origin seeded and marked as their own."""
    lib, study = library_scope(a)
    model = actor_for_library(a, study)
    told_by, in_words = told_words(a)
    if getattr(a, "origin", None) not in (None, *ORIGINS):
        raise Refused("--origin is one of " + ", ".join(ORIGINS))
    if getattr(a, "origin", None) == "seeded" and not seeding:
        raise Refused("a work of the scientist's own enters through `library seed`, which marks it as theirs and keeps its full text in your library")
    what = str(a.what_to_add).strip()
    doi, src = norm_doi(what), None
    url = what if re.match(r"https?://\S+$", what) and not doi else None  # factory version 0.57.0: a published work with no DOI, by its address
    if url:
        if getattr(a, "stable_id", None) and " ".join(str(a.stable_id).split()) != url:
            raise Refused("a work added by its address takes that address as its stable id: leave --stable-id out")
        a.stable_id = url
    elif not doi:
        src = Path(what).expanduser()
        if not src.is_file():
            raise Refused(f"`{what}` is neither a DOI (10.xxxx/...) nor a file: add a work by its DOI, or a PDF or a text of an unpublished one")
        doi = norm_doi(a.doi) if getattr(a, "doi", None) else None
        if getattr(a, "doi", None) and not doi:
            raise Refused(f"`--doi {a.doi}` is not a DOI (10.xxxx/...)")
        if not doi and not getattr(a, "unpublished", False):
            raise Refused("a file is added with the work's DOI (`--doi 10.xxxx/...`) when it is published, so its record and its retraction "
                          "status can be asked; or, for a work that is not published, with `--unpublished`")
        if study is not None and (inside(src, study.d) or inside(src, repository_of(study))):
            raise Refused(f"{src} is inside the study's repository: a full text never goes in a repository. Move the file out (your library "
                          "keeps it, on this machine) and add it from there")
    file_sha = sha_file(src) if src else None
    stable = " ".join(str(getattr(a, "stable_id", None) or "").split()) or (f"sha256:{file_sha}" if src and not doi else None)
    if not doi and not stable:
        raise Refused("a work without a DOI has another stable id (`--stable-id`: a handle, an arXiv id, a URL that will not move)")
    if study is not None and (inside(your_library(), study.d) or inside(your_library(), repository_of(study))):
        raise Refused(f"your library ({your_library()}) is inside the study's repository, and it keeps full texts: set SCIENCE_FACTORY_HOME "
                      "to a folder outside any repository")
    have = lib.entries()
    for e in have:
        same = (doi and e.get("doi") == doi) or (stable and e.get("stable_id") == stable) or (file_sha and (e.get("full_text") or {}).get("sha256") == file_sha)
        if same:
            raise Refused(f"{lib.name()} already holds this work as {e['id']}: a work enters once (add a passage with `library passage`, "
                          "or change its role with `library role`)")
    roles = getattr(a, "role", None)
    if study is not None and not roles:
        raise Refused("a work in a study's library has a role, proposed when it is added: --role " + "|".join(LIBRARY_ROLES) + " (docs/LIBRARY.md)")
    if study is None and roles:
        raise Refused("a role is a work's place in one study: give --role with --study, never in your library")
    if study is not None and roles not in LIBRARY_ROLES:
        raise Refused(f"--role is one of {', '.join(LIBRARY_ROLES)} (docs/LIBRARY.md)")
    mine = None
    if study is not None:  # your library may hold the work already: its metadata and its text are taken from there
        with contextlib.suppress(Refused):
            mine = next((e for e in Library.yours().entries() if (doi and e.get("doi") == doi) or (stable and e.get("stable_id") == stable)
                         or (file_sha and (e.get("full_text") or {}).get("sha256") == file_sha)), None)
    meta, why_not = None, None
    if doi and not getattr(a, "no_lookup", False):
        meta, why_not = read_doi(doi)
        if why_not == NOT_AT_CROSSREF:  # "no such DOI" is told from "could not be reached": doi.org says whether anybody registered it
            known = doi_registered(doi)
            if known is False:
                raise Refused(f"the DOI {doi} does not exist: Crossref holds no record of it, and doi.org says no such DOI is registered. "
                              "Check the DOI against the work's own page. Nothing was added")
            why_not = ("the DOI is registered, not with Crossref (a dataset's DOI is usually registered elsewhere), so its record was not read"
                       if known is True else f"{NOT_AT_CROSSREF}, and doi.org could not be asked whether it is registered ({known})")
    elif doi:
        why_not = "not asked (--no-lookup)"
    given = {"title": " ".join(str(getattr(a, "title", None) or "").split()) or None, "authors": authors_of(getattr(a, "authors", None)),
             "year": getattr(a, "year", None), "where": " ".join(str(getattr(a, "where", None) or "").split()) or None}
    if meta:
        source = {"from": "the DOI, read from Crossref", "at": now()[:10]}
        other = ([] if not given["authors"] or not meta["authors"] or same_family(first_family(given["authors"]), first_family(meta["authors"]))
                 else ["first author"]) + (["year"] if given["year"] and meta["year"] and str(given["year"]) != str(meta["year"]) else [])
        if other:  # after the review of 0.57.0, M1: the cheapest guard against a DOI that is another paper's
            raise Refused(f"the DOI {doi} is {first_family(meta['authors']) or 'a work with no author named'} ({meta['year'] or 'no year'}), {meta['title']}; "
                          f"what was given is {first_family(given['authors']) or 'no author'} ({given['year'] or 'no year'})"
                          + (f", {given['title']}" if given["title"] else "") + f": the {' and the '.join(other)} {'differ' if len(other) > 1 else 'differs'}. Check the DOI against the "
                          "work's own page; if the DOI is right, give the first author and the year as its record has them. Nothing was added")
        differ = [k for k in ("title",) if given[k] and " ".join(str(given[k]).lower().split()) != " ".join(str(meta[k]).lower().split())]
        if differ:
            print(f"note: the DOI's record differs from what was given ({', '.join(differ)}); the DOI's is kept", file=sys.stderr)
        fields = {k: meta[k] or given[k] for k in ("title", "authors", "year", "where")}
        retraction = meta["retraction"]
    elif mine:
        source = {"from": "your library", "at": now()[:10], **({"doi_not_read": why_not} if why_not else {})}
        fields = {k: mine.get(k) for k in ("title", "authors", "year", "where")}
        retraction = mine.get("retraction") or {"status": RETRACTION_NOT_CHECKED, "checked": None, "how": "never asked"}
    else:
        source = {"from": "given by whoever added it", "at": now()[:10]}
        if doi:
            source["doi_not_read"] = why_not
        fields = given
        retraction = {"status": RETRACTION_NOT_CHECKED, "checked": None,
                      "how": (f"the DOI could not be read: {why_not}" if doi else "a work with no DOI has none to ask" if url
                              else "an unpublished work has no DOI to ask")}
    for e in have:  # the same work by another door: the same first author, year and title
        if (fields.get("title") and str(e.get("title") or "").lower() == str(fields["title"]).lower() and e.get("year") == fields.get("year")
                and str((e.get("authors") or [""])[0]).split(",")[0].lower() == str((fields.get("authors") or [""])[0]).split(",")[0].lower()):
            raise Refused(f"{lib.name()} already holds this work as {e['id']} (the same first author, year and title): a work enters once")
    if retraction.get("status") == RETRACTED:
        raise Refused(f"the work is retracted ({retraction.get('how')}): a retracted work does not enter the library")
    missing = [k for k in ("title", "authors", "year") if not fields.get(k)]
    if missing:
        raise Refused(("the DOI could not be read (" + str(why_not) + "), so " if doi and not meta else "")
                      + "give " + ", ".join(f"--{k}" for k in missing) + " as the work itself gives them (--authors \"Family, Given; Family, Given\")")
    if not (isinstance(fields["year"], int) and 1500 <= fields["year"] <= int(now()[:4]) + 1):
        raise Refused("--year is the year the work appeared, four digits")
    entry = {"id": (mine or {}).get("id") if mine and (mine or {}).get("id") not in {e["id"] for e in have} else
             entry_key(fields["authors"], fields["year"], {e["id"] for e in have}),
             "doi": doi, "stable_id": stable if not doi else (stable or None), "title": fields["title"], "authors": list(fields["authors"]),
             "year": fields["year"], "where": fields.get("where"),
             **{k: (meta or mine or {}).get(k) for k in ("journal", "volume", "number", "pages") if (meta or mine or {}).get(k)}, "metadata": source}
    given_doi = DOI_FORM.match(what if norm_doi(what) else str(getattr(a, "doi", None) or "").strip())
    if doi and given_doi and given_doi.group(1).rstrip(".") != doi:  # a DOI is found in any case, and printed as it was given
        entry["doi_as_given"] = given_doi.group(1).rstrip(".")
    kind = "added" if (told_by or str(a.by).startswith("human:")) else "found"
    if seeding or ((mine or {}).get("origin") or {}).get("kind") == "seeded":
        kind = "seeded"  # a study's entry of one of your own works keeps that it is yours
    if getattr(a, "origin", None) and a.origin != kind and kind != "seeded":
        raise Refused(f"the origin is {ORIGINS[kind]} here: " + ("a work the scientist asked for is added with --told-by and --in-words"
                                                               if kind == "found" else "a work a person adds, or asks for, is added by the scientist"))
    entry["origin"] = {"kind": kind, "in_words": ORIGINS[kind], "by": a.by, **({"model": model} if model else {}), "at": now(),
                       **({"told_by": told_by, "said": in_words, "standing": TOLD} if told_by else {})}
    confirmed = getattr(a, "found_confirmed", None)  # `library find --confirm`: the agent found it, and the scientist said yes to the list
    if confirmed and kind == "found":
        entry["origin"]["confirmed"] = {"told_by": confirmed[0], "said": confirmed[1], "standing": TOLD, "at": now()}
    if seeding:
        entry["own"] = {"is": OWN_WORDS, "by": a.by, "at": now(), **({"told_by": told_by, "said": in_words, "standing": TOLD} if told_by else
                                                                     {"standing": "your own command"})}
        entry["candidates"] = []
    elif (mine or {}).get("own"):
        entry["own"] = {"is": OWN_WORDS, "from": "your library", "library_id": mine.get("id")}
    found = {k: " ".join(str(getattr(a, k2, None) or "").split()) for k, k2 in (("kind", "kind"), ("product", "product"), ("at", "found_at"), ("read", "read"))}
    if any(found.values()):  # factory version 0.57.0: what the skill find-the-literature found it as, where it was read and how much of it
        if study is None:
            raise Refused("--kind, --product, --found-at and --read describe a work's place in one study: give them with --study")
        if found["read"] and found["read"] not in READ_KINDS:
            raise Refused("--read says how much of the work was read, one of: " + ", ".join(READ_KINDS))
        if found["kind"] and found["kind"] not in LITERATURE_KINDS:
            raise Refused("--kind is one of " + ", ".join(LITERATURE_KINDS))
        if found["at"] and not re.match(r"https?://\S+$", found["at"]):
            raise Refused("--found-at is the address the work was found and read at (https://...)")
        if found["kind"] == "data" and not found["product"]:
            raise Refused("a data citation names its product (--product), as the provider names it")
        entry["found"] = {k: v for k, v in found.items() if v}
    entry["passages"] = passages_given(a)
    # after the review of 0.57.0 (L7): a work the writer adds itself, with no word of the scientist's and no list they confirmed, says where
    # it was read and holds a passage from there; a DOI, a title and a year alone could be written from memory
    if (study is not None and WRITER_ACTOR.fullmatch(str(a.by)) and not told_by and not getattr(a, "found_confirmed", None)
            and not (found["at"] and entry["passages"])):
        raise Refused("a work the writer adds itself gives the address it was read at (--found-at https://...) and a passage from what was read "
                      "(--passage-at \"<where>\" --passage \"<the words, as the work has them>\"): a work is never added from memory. Nothing was added")
    too_much = work_words_problem(entry["passages"])
    if too_much:
        raise Refused(too_much)
    if study is not None:
        proposal = {"role": roles, "by": a.by, **({"model": model} if model else {}), "at": now()}
        entry["role"] = {"is": roles, "proposed": proposal, "confirmed": None, "history": [dict(proposal, kind="proposed")]}
    entry["retraction"] = retraction
    kept = None
    if src:  # a full text stays on this machine, in your library, never in a repository
        kept = keep_full_text(src, entry, file_sha, a.by, model)
    entry["full_text"] = ({"in_your_library": True, "file": kept, "sha256": file_sha} if kept else
                          {"in_your_library": bool(mine and (mine.get("full_text") or {}).get("in_your_library")), "sha256": file_sha})
    problems = passage_problems(entry) if entry["passages"] else []
    if problems:
        raise Refused("; ".join(problems) + ". Nothing was added")
    lib.save(have + [entry], a.by, model, f"added {entry['id']}" + (f", role {roles} proposed" if roles else ""))
    said = ("read from the DOI" if meta else f"the DOI could not be read ({why_not}), so as given" if doi and not mine
            else "from your library" if mine else "as given; a work with no DOI has none to ask" if url
            else "as given; an unpublished work has no DOI to ask")
    print(f"added to {lib.name()}: {entry['id']}, {cited_forms(entry)[0]}, {entry['title']} ({origin_words(entry)}; metadata {said}; "
          f"{retraction_words(entry)})"
          + (f"; role {roles}, proposed by {a.by}, for the scientist to confirm" if study is not None else "")
          + (f"; {len(entry['passages'])} passage(s)" if entry["passages"] else "")
          + ("; its full text is kept in your library, on this machine" if kept else ""))
    a.added_id = entry["id"]  # the id the add gave, for a caller that goes on with the entry (`library find --confirm`); never looked up by title
    return 0


def keep_full_text(src: Path, entry: dict, sha: str, by: str, model) -> str | None:
    """Copy a work's file into your library (texts/<id><suffix>), and its metadata with it once; the path kept, from your library's
    folder. None when your folder cannot be written (inside the agent's sandbox): then no text is kept, which the entry says."""
    yours = Library.yours()
    try:
        mine = yours.entries()
        rel = f"texts/{entry['id']}{src.suffix.lower()}"
        dest = your_library() / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.is_file() or sha_file(dest) != sha:
            shutil.copyfile(src, dest)
        if not any((entry.get("doi") and e.get("doi") == entry["doi"]) or (e.get("full_text") or {}).get("sha256") == sha for e in mine):
            yours.save(mine + [{**{k: v for k, v in entry.items() if k not in ("role", "passages")}, "passages": [],
                                "full_text": {"in_your_library": True, "file": rel, "sha256": sha}}], by, model, f"added {entry['id']}")
        return rel
    except (OSError, Refused) as e:
        print(f"note: the full text was not kept in your library ({' '.join(str(e).split())[:120]}); the entry records its checksum only", file=sys.stderr)
        return None


def library_passage(a) -> int:
    """A passage relied on, added to an entry: its words, where it is, and its checksum."""
    lib, study = library_scope(a)
    model = actor_for_library(a, study)
    entries = lib.entries()
    e = next((x for x in entries if x["id"] == a.id), None)
    if e is None:
        raise Refused(f"{lib.name()} has no entry {a.id}: add the work first (`sf.py library add`)")
    a.passage_at, a.passage = [a.at], [a.text]
    new = passages_given(a)[0]
    if any(x.get("sha256") == new["sha256"] for x in e.get("passages") or []):
        raise Refused(f"{a.id} already holds this passage")
    new.update({"by": a.by, **({"model": model} if model else {}), "at_time": now()})
    trial = dict(e, passages=list(e.get("passages") or []) + [new])
    problems = passage_problems(trial) + [q for q in [work_words_problem(trial["passages"])] if q]
    if problems:
        raise Refused("; ".join(problems) + ". Nothing was added")
    e["passages"] = trial["passages"]
    lib.save(entries, a.by, model, f"a passage added to {a.id} ({new['at']})")
    print(f"passage added to {a.id} in {lib.name()}: {new['at']}, checksum {new['sha256'][:12]}")
    return 0


def library_read(a) -> int:
    """A later reading of a work of the study's library (factory version 0.58.0, the skill read-the-works): how much of it was read and at
    which address, recorded on the entry beside how it was first found (`readings`). How much of each work was read is then the most any
    reading declares; nothing checks the reading itself."""
    if not getattr(a, "study", None):
        raise Refused("a reading is recorded on a work of one study's library: name it with --study")
    lib, study = library_scope(a)
    model = actor_for_library(a, study)
    if a.read not in READ_KINDS:
        raise Refused("--read says how much of the work was read, one of: " + ", ".join(READ_KINDS))
    at = " ".join(str(a.found_at or "").split())
    if not re.match(r"https?://\S+$", at):
        raise Refused("--found-at is the address the work was read at (https://...): a work is never read from memory. Nothing was recorded")
    entries = lib.entries()
    e = next((x for x in entries if x["id"] == a.id), None)
    if e is None:
        raise Refused(f"{lib.name()} has no entry {a.id}: add the work first (`sf.py library add`, or the skill find-the-literature)")
    e["readings"] = list(e.get("readings") or []) + [{"read": a.read, "at": at, "by": a.by, **({"model": model} if model else {}), "at_time": now()}]
    lib.save(entries, a.by, model, f"a reading of {a.id} recorded ({a.read})")
    print(f"reading recorded on {a.id} in {lib.name()}: {a.read}, at {at}. How much of the work was read now counts as {read_of(e)}, "
          "as declared" + (" (the work's reading note counts as it says)" if any(x.get("note") for x in e.get("readings") or []) else "")
          + "; nothing checks a reading. Its passages are added with `sf.py library passage`.")
    return 0


def read_most(e: dict) -> str | None:
    """How much of a work was read, the most of what found it (`found.read`) and each later reading (`readings`) declare, in the order full
    text, abstract, excerpt; the dataset's page counts where nothing else is declared. None where nothing is declared."""
    said = [r for r in [(e.get("found") or {}).get("read"), *[x.get("read") for x in e.get("readings") or []]] if r in READ_KINDS]
    return next((k for k in ("full text", "abstract", "excerpt", "the dataset's page") if k in said), None)


def library_role(a) -> int:
    """A work's role in a study: proposed by an agent, or the scientist's word told to the agent, recorded in their words with the
    standing `told the agent`."""
    if not getattr(a, "study", None):
        raise Refused("a role is a work's place in one study: name it with --study")
    lib, study = library_scope(a)
    model = actor_for_library(a, study)
    if a.role not in LIBRARY_ROLES:
        raise Refused(f"the role is one of {', '.join(LIBRARY_ROLES)} (docs/LIBRARY.md)")
    told_by, in_words = told_words(a)
    if str(a.by).startswith("human:"):
        raise Refused("the scientist's confirmation of a role is their word to the agent, which records it with --told-by and --in-words "
                      "(standing: told the agent)")
    entries = lib.entries()
    e = next((x for x in entries if x["id"] == a.id), None)
    if e is None:
        raise Refused(f"{lib.name()} has no entry {a.id}: add the work first (`sf.py library add`)")
    r = dict(e.get("role") or {})
    history = list(r.get("history") or ([dict(r["proposed"], kind="proposed")] if r.get("proposed") else []))
    if told_by:
        confirmed = {"role": a.role, "standing": TOLD, "told_by": told_by, "said": in_words, "by": a.by, "model": model, "at": now()}
        r = {"is": a.role, "proposed": r.get("proposed"), "confirmed": confirmed, "history": history + [dict(confirmed, kind="confirmed")]}
        said = f"{a.id} is {a.role}, as {told_by} told the agent (standing: {TOLD})"
    else:
        if (r.get("confirmed") or {}).get("role"):
            raise Refused(f"{r['confirmed'].get('told_by') or 'the scientist'} confirmed {a.id} as {r['confirmed']['role']}: an agent proposes no other role over "
                          "it; a change is the scientist's word, told to the agent (--told-by, --in-words)")
        if r.get("is") in ("contradicts", *RELIED_ON) and a.role != r.get("is"):
            raise Refused(f"{a.id} is {r['is']}: a work that contradicts the result, or one the analysis relied on, is moved to another role only "
                          "on the scientist's word, told to the agent (--told-by, --in-words), even before they confirmed it")
        proposal = {"role": a.role, "by": a.by, "model": model, "at": now()}
        r = {"is": a.role, "proposed": proposal, "confirmed": None, "history": history + [dict(proposal, kind="proposed")]}
        said = f"{a.id} proposed as {a.role} by {a.by}, for the scientist to confirm"
    e["role"] = r
    lib.save(entries, a.by, model, said)
    print(f"{said}. {LIBRARY_ROLES[a.role][0]}: {LIBRARY_ROLES[a.role][1]}.")
    return 0


def library_list(a) -> int:
    """Both libraries: yours, and with --study the study's, an entry a line (or as JSON)."""
    yours = Library.yours().entries()
    theirs = Library.of_study(Study(a.study).d).entries() if getattr(a, "study", None) else None
    if getattr(a, "json", False):
        print(json.dumps({"yours": {"file": str(Library.yours().path), "entries": yours},
                          **({"study": {"file": str(Library.of_study(Study(a.study).d).path), "entries": theirs}} if theirs is not None else {})},
                         indent=1, ensure_ascii=False))
        return 0
    print(f"Your library ({Library.yours().path}): " + (f"{len(yours)} work(s)" if yours else "empty"))
    for e in yours:
        print(entry_line(e, "yours", yours))
    if theirs is not None:
        print(f"The study's library ({Library.of_study(Study(a.study).d).path}): " + (f"{len(theirs)} work(s)" if theirs else "empty"))
        for e in theirs:
            print(entry_line(e, "the study's", theirs))
    return 0


def library_show(a) -> int:
    """One entry in full, from the study's library where --study names one, else from yours."""
    lib = Library.of_study(Study(a.study).d) if getattr(a, "study", None) else Library.yours()
    e = lib.find(a.id)
    if e is None:
        raise Refused(f"{lib.name()} has no entry {a.id}")
    print(f"# {e['id']}, in {lib.name()}\n" + yaml.safe_dump(e, sort_keys=False, allow_unicode=True, width=120).rstrip())
    if e.get("role"):
        where, must = LIBRARY_ROLES[e["role"]["is"]]
        print(f"# As {e['role']['is']}: it goes in {where}; what must be said: {must}.")
    return 0


def library_check(a) -> int:
    """Every entry checked: the file as the tool and the study log wrote it, each passage's checksum and, where your library holds the
    text, the passage in it; each DOI's retraction status asked again and recorded with the date. Refused (2) when any fails; when a
    status could not be asked, it says so with the date of the last check and ends 1, never that all is well."""
    lib, study = library_scope(a)
    entries = lib.entries()
    if getattr(a, "no_lookup", False):
        unchecked = [f"{e['id']}: not asked (--no-lookup); {retraction_words(e)}" for e in entries]
    else:
        model = actor_for_library(a, study)
        unchecked = ask_retractions(lib, None, a.by, model)
        entries = lib.entries()
    problems = [q for e in entries for q in passage_problems(e) + retraction_problems(e)]
    if problems:
        raise Refused(f"{lib.name()}: " + "; ".join(problems))
    if unchecked:
        print(f"{lib.name()}: the files, the passages and the log hold for {len(entries)} work(s), and nothing is retracted as last "
              f"checked; but the retraction status of {len(unchecked)} of {len(entries)} could not be checked now: " + "; ".join(unchecked))
        return 1
    print(f"{lib.name()}: {len(entries)} work(s) hold: the files, the passages and the log, and no work is retracted, each asked of Crossref today")
    return 0


# ---- seeding with your own work (factory version 0.55.0) -------------------------------------------------------------------------
def library_seed(a) -> int:
    """One of the scientist's own works into your library: origin seeded, marked as their own, its full text kept there and nowhere
    else. An agent seeds only on the scientist's word that the work is theirs (--told-by, --in-words)."""
    if getattr(a, "study", None):
        raise Refused("a work of your own is seeded into your library, where its full text stays on this machine; a study takes what it "
                      "uses from there with `library add --study ...`, by its DOI or by the file your library keeps (texts/ in your library), "
                      "which keeps that it is yours")
    if str(a.by).startswith("agent:") and not (getattr(a, "told_by", None) and getattr(a, "in_words", None)):
        raise Refused("an agent seeds a work only on the scientist's word that it is their own: give --told-by (their name in words) and "
                      "--in-words (what they said)")
    src = Path(str(a.what_to_add)).expanduser()
    for what, where in (("the file", src.parent if src.is_file() else None), ("your library", your_library())):
        top = git_working_tree(where) if where is not None else None
        if top is not None:
            raise Refused(f"{what} ({src if what == 'the file' else your_library()}) is inside a git repository ({top}): a full text never goes "
                          + ("in a repository. Move the file out first (your library keeps a copy, on this machine) and seed it from there"
                             if what == "the file" else "in a repository. Set SCIENCE_FACTORY_HOME to a folder outside any repository"))
    a.study, a.role, a.origin = None, None, None
    code = library_add(a, seeding=True)
    print("Next: the analyst reads it and records its claims, methods and datasets as candidates, each with its passage (`sf.py library "
          "candidate`, the skill seed-from-your-work). Nothing from it is used until you confirm it, told to the agent (`library confirm`).")
    return code


def git_working_tree(folder) -> Path | None:
    """The top of the git working tree a folder is in, or None (not in one, or no git). The folder need not exist yet: its nearest
    existing parent is asked."""
    f = Path(folder).expanduser()
    while not f.exists() and f != f.parent:
        f = f.parent
    got = git("-C", str(f), "rev-parse", "--show-toplevel")
    return Path(got.stdout.strip()) if got is not None and got.returncode == 0 and got.stdout.strip() else None


def seeded_entry(entries: list, key: str) -> dict:
    e = next((x for x in entries if x.get("id") == key or (x.get("doi") and x.get("doi") == norm_doi(key))
              or (x.get("stable_id") and x.get("stable_id") == key)), None)
    if e is None:
        raise Refused(f"your library has no entry {key}: seed the work first (`sf.py library seed`)")
    if not e.get("own"):
        raise Refused(f"{e['id']} is not one of your own works (it was not seeded): only a work seeded with `library seed` has candidates")
    return e


def period_day(text, last: bool) -> str:
    """YYYY, YYYY-MM or YYYY-MM-DD as a day: the first of the period, or with `last` its last."""
    t = str(text or "").strip()
    try:
        if re.fullmatch(r"\d{4}", t):
            return f"{t}-12-31" if last else f"{t}-01-01"
        if re.fullmatch(r"\d{4}-\d{2}", t):
            d = dt.date(int(t[:4]), int(t[5:]), 1)
            if last:
                d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
            return d.isoformat()
        return dt.date.fromisoformat(t).isoformat()
    except ValueError:
        raise Refused(f"`{t}` is not a date: give YYYY, YYYY-MM or YYYY-MM-DD")


def library_candidate(a) -> int:
    """A claim, a method or a dataset of one of your own works, recorded as a candidate with the passage it is read from. A candidate is
    not used until the scientist confirms it (`library confirm`)."""
    lib = Library.yours()
    model = actor_for_library(a, None)
    entries = lib.entries()
    e = seeded_entry(entries, a.id)
    if a.kind not in CANDIDATE_KINDS:
        raise Refused("--kind is one of " + ", ".join(CANDIDATE_KINDS))
    says = " ".join(str(a.says or "").split())
    if word_count(says) < 5 or word_count(says) > SAYS_WORDS:
        raise Refused(f"--says is {CANDIDATE_KINDS[a.kind]}, in your words and in a sentence or two (five to {SAYS_WORDS} words)")
    a.passage_at, a.passage = [a.at], [a.text]
    passage = passages_given(a)[0]
    problems = passage_problems({"id": e["id"], "doi": e.get("doi"), "stable_id": e.get("stable_id"), "passages": [passage]})
    if problems:
        raise Refused("; ".join(problems) + ". Nothing was recorded")
    cands = list(e.get("candidates") or [])
    if any(c["kind"] == a.kind and sha_text(c["says"]) == sha_text(says) for c in cands):
        raise Refused(f"{e['id']} already holds this {a.kind} as a candidate")
    extra = {}
    if a.kind == "dataset":
        if not str(a.product or "").strip() or not a.period_from or not a.period_until:
            raise Refused("a dataset names its product (--product, as the provider names it), and the period the work used (--from, --until: "
                          "YYYY, YYYY-MM or YYYY-MM-DD); give its version or release (--version) and its region (--region) where the work says")
        extra = {"product": " ".join(a.product.split()), "version": " ".join(str(a.version or "").split()) or None,
                 "from": period_day(a.period_from, False), "until": period_day(a.period_until, True),
                 "region": " ".join(str(a.region or "").split()) or None}
        if extra["from"] > extra["until"]:
            raise Refused("--from is after --until")
    elif any(getattr(a, k, None) for k in ("product", "version", "period_from", "period_until", "region")):
        raise Refused("--product, --version, --from, --until and --region describe a dataset (--kind dataset)")
    if getattr(a, "code", None):
        if a.kind != "method":
            raise Refused("--code names where a method's code is (--kind method)")
        extra["code"] = " ".join(str(a.code).split())
    cid = f"{a.kind}-{sum(1 for c in cands if c['kind'] == a.kind) + 1}"
    cand = {"id": cid, "kind": a.kind, "says": says, "passage": passage, **extra,
            "proposed": {"by": a.by, **({"model": model} if model else {}), "at": now()}, "confirmed": None}
    e["candidates"] = cands + [cand]
    lib.save(entries, a.by, model, f"candidate {cid} of {e['id']}")
    print(f"candidate {cid} of {e['id']} recorded ({CANDIDATE_KINDS[a.kind]}): \"{says}\" ({passage['at']}). It is not used until the scientist "
          "confirms it, told to the agent (`sf.py library confirm`)"
          + (". Once confirmed it becomes working data, already analysed, on the record the held-out tool reads, and no hold-out may overlap it"
             if a.kind == "dataset" else ". Once confirmed it can start an exploratory study or a study (`--from-own-claim`)" if a.kind == "claim"
             else ". Once confirmed its code can become a method (`explore.py promote --from-library`)"))
    return 0


def dataset_in_words(c: dict) -> str:
    return (f"{c['product']}" + (f" {c['version']}" if c.get("version") else "") + f", {c['from']} to {c['until']}, "
            + (c["region"] if c.get("region") else "every region (the work names none)"))


def analysed_line(e: dict, c: dict, entries: list) -> dict:
    """The line the record of held-out proposals keeps for a confirmed dataset: working data, already analysed."""
    return {"kind": ANALYSED_KIND, "product": c["product"], "version": c.get("version"), "from": c["from"], "until": c["until"],
            "region": c.get("region"), "library": e["id"], "cited": cited_forms(e, entries)[0], "title": e.get("title"),
            **({"doi": e["doi"]} if e.get("doi") else {"stable_id": e.get("stable_id")}), "candidate": c["id"],
            "passage": {"at": c["passage"]["at"], "sha256": c["passage"]["sha256"]},
            "confirmed": {k: c["confirmed"].get(k) for k in ("told_by", "standing", "at")}, "in_words": dataset_in_words(c), "at": now()}


def put_on_held_out_record(studies, line: dict) -> Path | None:
    """Append the line to the record beside the studies, once; the record's path, or None when it was there already."""
    folder = Path(studies)
    if not folder.is_dir():
        raise Refused(f"there is no folder of studies at {folder}: name the one whose held-out data this bears on (--studies)")
    rec = folder / HELD_OUT_RECORD
    last = None
    for ln in common.json_lines(rec, keep_unreadable=False) if rec.is_file() else []:
        if ln.get("kind") in (ANALYSED_KIND, WITHDRAWN_KIND) and ln.get("library") == line["library"] and ln.get("candidate") == line["candidate"]:
            last = ln
    if (last or {}).get("kind") == line["kind"] or (last is None and line["kind"] == WITHDRAWN_KIND):
        return None
    with rec.open("a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    return rec


def library_confirm(a) -> int:
    """The scientist's word that a candidate is right, told to the agent (standing `told the agent`). A confirmed dataset goes on the record
    beside the studies as working data, already analysed; confirmed again with another --studies, it goes on that record too."""
    if str(a.by).startswith("human:"):
        raise Refused("your confirmation of a candidate is your word to the agent, which records it with --told-by and --in-words (standing: "
                      "told the agent)")
    lib = Library.yours()
    model = actor_for_library(a, None)
    told_by, in_words = told_words(a)
    entries = lib.entries()
    e = seeded_entry(entries, a.id)
    c = next((x for x in e.get("candidates") or [] if x["id"] == a.candidate), None)
    if c is None:
        raise Refused(f"{e['id']} has no candidate {a.candidate}: " + (", ".join(x["id"] for x in e.get("candidates") or []) or "none is recorded"))
    if getattr(a, "withdraw", False):
        return withdraw_candidate(lib, entries, e, c, a, model, told_by, in_words)
    if c.get("confirmed"):
        if c["kind"] != "dataset" or not getattr(a, "studies", None):
            raise Refused(f"{c['id']} of {e['id']} is confirmed already ({c['confirmed']['told_by']} told the agent on {c['confirmed']['at'][:10]})")
        rec = put_on_held_out_record(a.studies, analysed_line(e, c, entries))
        print(f"{c['id']} of {e['id']} was confirmed already; " + (f"now also on the record {rec}, as working data, already analysed: "
                                                                  f"{dataset_in_words(c)}" if rec else "it is on that record already"))
        return 0
    if not told_by:
        raise Refused("a confirmation is the scientist's word told to the agent: give --told-by (their name in words) and --in-words (what they said)")
    c["confirmed"] = {"standing": TOLD, "told_by": told_by, "said": in_words, "by": a.by, "model": model, "at": now()}
    c.pop("withdrawn", None)
    c["history"] = list(c.get("history") or []) + [dict(c["confirmed"], kind="confirmed")]
    rec = None
    if c["kind"] == "dataset":
        rec = put_on_held_out_record(getattr(a, "studies", None) or "studies", analysed_line(e, c, entries))
        c["on_record"] = [str(rec or Path(getattr(a, "studies", None) or "studies") / HELD_OUT_RECORD)]
    lib.save(entries, a.by, model, f"candidate {c['id']} of {e['id']} confirmed, as {told_by} told the agent")
    print(f"{c['id']} of {e['id']} confirmed, as {told_by} told the agent (standing: {TOLD}): \"{c['says'].rstrip('.')}\""
          + (f". It is working data now, already analysed ({dataset_in_words(c)}), on the record {c['on_record'][0]}: a hold-out that "
             "overlaps it is refused" if c["kind"] == "dataset" else ""))
    return 0


def withdraw_candidate(lib, entries: list, e: dict, c: dict, a, model, told_by, in_words) -> int:
    """The scientist takes back a confirmed candidate, told to the agent: a dataset leaves the working data already analysed (a withdrawn
    line on each record it was put on, and on --studies), the history keeps both. A corrected one is recorded as a new candidate."""
    if not told_by:
        raise Refused("a withdrawal is the scientist's word told to the agent: give --told-by (their name in words) and --in-words (what they said)")
    if not c.get("confirmed"):
        raise Refused(f"{c['id']} of {e['id']} is not confirmed, so there is nothing to withdraw: it is not used")
    done = {"standing": TOLD, "told_by": told_by, "said": in_words, "by": a.by, "model": model, "at": now()}
    records = []
    if c["kind"] == "dataset":
        for folder in dict.fromkeys([str(Path(r).parent) for r in c.get("on_record") or []] + ([a.studies] if getattr(a, "studies", None) else [])):
            if Path(folder).is_dir():
                line = {**analysed_line(e, c, entries), "kind": WITHDRAWN_KIND, "withdrawn": {k: done[k] for k in ("told_by", "said", "at")}}
                if put_on_held_out_record(folder, line):
                    records.append(str(Path(folder) / HELD_OUT_RECORD))
    c["history"] = list(c.get("history") or [dict(c["confirmed"], kind="confirmed")]) + [dict(done, kind="withdrawn")]
    c["confirmed"], c["withdrawn"] = None, done
    lib.save(entries, a.by, model, f"candidate {c['id']} of {e['id']} withdrawn, as {told_by} told the agent")
    print(f"{c['id']} of {e['id']} withdrawn, as {told_by} told the agent (standing: {TOLD}); it is no longer used"
          + (f". It is no longer working data already analysed on {', '.join(records) or 'any record'}; record the corrected dataset as a new "
             "candidate and confirm that" if c["kind"] == "dataset" else ""))
    return 0


def confirmed_claims_hint() -> str:
    """For a start that names no claim of the scientist's: their confirmed claims, so a question that tests one is said to (M3)."""
    try:
        mine = Library.yours().entries()
    except Refused:
        return ""
    got = [f"{e['id']}:{c['id']}" for e in mine if e.get("own") for c in e.get("candidates") or [] if c["kind"] == "claim" and c.get("confirmed")]
    return ("note: your library holds confirmed claims of your own work (" + ", ".join(got[:6]) + "): if this question tests one, ask the "
            "scientist and start again with --from-own-claim, so the reviewer is told") if got else ""


def own_claim_for(spec: str) -> dict:
    """`ENTRY:CANDIDATE`, a confirmed claim of one of your own works, as a start records it: the entry, the claim and its passage."""
    key, _, cid = str(spec or "").rpartition(":")
    if not key or not cid:
        raise Refused("--from-own-claim is ENTRY:CANDIDATE, a claim of your own work in your library (for example smith2019:claim-1)")
    entries = Library.yours().entries()
    e = seeded_entry(entries, key)
    c = next((x for x in e.get("candidates") or [] if x["id"] == cid), None)
    if c is None or c["kind"] != "claim":
        raise Refused(f"{e['id']} has no claim {cid}: its claims are " + (", ".join(x["id"] for x in e.get("candidates") or [] if x["kind"] == "claim") or "none"))
    if not c.get("confirmed"):
        raise Refused(f"{cid} of {e['id']} is not confirmed: the scientist confirms a claim, told to the agent (`library confirm`), before it starts anything")
    return {"library": e["id"], "cited": cited_forms(e, entries)[0], "title": e.get("title"),
            "link": link_of(e) or (e.get("stable_id") if not str(e.get("stable_id") or "").startswith("sha256:") else None),
            "published": bool(e.get("doi")), "candidate": cid, "claim": c["says"], "passage": dict(c["passage"]),
            "confirmed": {k: c["confirmed"].get(k) for k in ("told_by", "standing", "at")}}


def method_provenance(spec: str) -> dict:
    """`ENTRY` or `ENTRY:CANDIDATE`: the work in your library whose code a promoted method is, as method.json and its README record it.
    A candidate named is a method of one of your own works, confirmed."""
    key, _, cid = str(spec or "").partition(":")
    entries = Library.yours().entries()
    e = next((x for x in entries if x.get("id") == key or (x.get("doi") and x["doi"] == norm_doi(key)) or x.get("stable_id") == key), None)
    if e is None:
        raise Refused(f"your library has no entry {key}: add the work, or seed it if it is yours (`sf.py library seed`), first")
    c = None
    if cid:
        c = next((x for x in seeded_entry(entries, key).get("candidates") or [] if x["id"] == cid and x["kind"] == "method"), None)
        if c is None or not c.get("confirmed"):
            raise Refused(f"{cid} is not a confirmed method of {e['id']}: the scientist confirms it first, told to the agent (`library confirm`)")
    return {"library": e["id"], "cited": cited_forms(e, entries)[0], "title": e.get("title"),
            **({"doi": e["doi"]} if e.get("doi") else {"stable_id": e.get("stable_id")}), "own": bool(e.get("own")),
            **({"candidate": c["id"], "says": c["says"], "code": c.get("code"), "confirmed": {k: c["confirmed"].get(k) for k in ("told_by", "standing", "at")}}
               if c else {})}


def method_provenance_words(m: dict) -> str:
    return (f"\n\nIt is the code of {m['cited']}, \"{m['title']}\"" + (f" (https://doi.org/{m['doi']})" if m.get("doi") else "")
            + f", in your library as {m['library']}" + (", the scientist's own work" if m.get("own") else "")
            + (f"; its method {m['candidate']}, \"{m['says']}\", as {m['confirmed']['told_by']} confirmed it to the agent"
               + (f"; the code came from {m['code']}" if m.get("code") else "") if m.get("candidate") else "")
            + ". It has the same simulation study as any other method: that a paper used it is no evidence that it works on this data.\n")


def own_claim_paragraph(c: dict) -> str:
    """The tool's paragraph at the end of the request of a question that tests the scientist's own claim."""
    return (f"{OWN_CLAIM_HEAD} This question tests a claim of your own work, {c['cited']}, \"{c['title']}\" ({c.get('link') or ('published' if c.get('published') else 'not published')}), in your "
            f"library as {c['library']}, its {c['candidate']} as {c['confirmed']['told_by']} confirmed it to the agent: \"{c['claim'].rstrip('.')}.\" The "
            f"passage it rests on ({c['passage']['at']}): \"{c['passage']['text']}\" Testing your own claim invites confirmation bias, so the "
            "reviewer and the referee are told the claim is yours and asked to look for it, and the held-out data must be data that work did not use.")


def own_claim_of(ev: list) -> dict | None:
    """The scientist's own claim the study or exploratory study was started from, or None."""
    start = next((e for e in ev if e["kind"] in ("study.started", "exploration.started")), None)
    return (start or {}).get("data", {}).get("own_claim")


def own_claim_alert(ev: list) -> str:
    c = own_claim_of(ev)
    return (f"**This tests your own claim.** It started from {c['cited']}, {c['candidate']}: \"{words_of(c['claim'], 30)}\" Ask yourself "
            "whether you would accept this result as readily if it went against you: testing your own claim invites confirmation bias, "
            "and the reviewer was asked to look for it.") if c else ""


def own_claim_status(ev: list) -> dict:
    """For `status`: that the work tests the scientist's own claim, and what a review of it must say."""
    c = own_claim_of(ev)
    return {"own_claim": (f"this tests the scientist's own claim, {c['cited']} ({c['candidate']}): \"{c['claim']}\". The tool checked the held-out "
                          "data against the scientist's seeded datasets (product, version, period and region); a review and a referee's report "
                          f"of it carry a line that begins `Confirmation bias:`, in at least {BIAS_LINE_WORDS} words of their own, on the choices that "
                          "favour the claim and a reading kinder to it than the record allows")} if c else {}


def bias_review_problem(ev: list, text: str) -> str | None:
    """A review or a referee's report of work that tests the scientist's own claim speaks to confirmation bias; None when it does or
    when the work tests no claim of theirs."""
    c = own_claim_of(ev)
    if not c:
        return None
    lines = [m.group(1) for m in BIAS_LINE.finditer(str(text or ""))]
    own = " ".join(" ".join(x.split()) for x in lines).casefold()
    tool_lines = [own_claim_paragraph(c), *own_claim_page_line([{"kind": "study.started", "data": {"own_claim": c}}])[:1], own_claim_alert([{"kind": "study.started", "data": {"own_claim": c}}])]
    for phrase in tuple(" ".join(t.split()).casefold() for t in tool_lines if t) + TOOL_BIAS_PHRASES:  # the tool's own words first, whole
        own = own.replace(phrase, " ")
    if word_count(own) >= BIAS_LINE_WORDS:
        return None
    return (f"this work tests the scientist's own claim ({c['cited']}, {c['candidate']}), and the report has no line of its own on confirmation "
            f"bias: write a line that begins `Confirmation bias:` with at least {BIAS_LINE_WORDS} words of your own, on what the tool cannot "
            "check: (a) the choices that favour the claim, and (b) a reading kinder to the claim than the record allows. The tool already "
            "checked the held-out data against the scientist's seeded datasets")


def seeded_papers() -> list:
    """Your own works in your library, as the fit note names them: who and when, the title, and whether it is published."""
    try:
        mine = Library.yours().entries()
    except Refused:
        return []
    named = [f"{cited_forms(e, mine)[0]}, \"{e.get('title')}\" (published)" for e in mine if e.get("own") and e.get("doi")]
    hidden = sum(1 for e in mine if e.get("own") and not e.get("doi"))  # an unpublished title stays home: a model cannot have read it
    return named + ([f"and {hidden} unpublished work(s) of yours, not named here, which a model cannot have read unless they were shared"] if hidden else [])


def build_library_parser(p, by_help: str) -> None:
    """`sf.py library add|find|seed|candidate|confirm|list|show|role|passage|check`, under the parser sf.py made for `library`."""
    lsub = p.add_subparsers(dest="what", required=True, metavar="<add|find|seed|candidate|confirm|list|show|role|passage|check>")

    def actor(q, required=True):
        q.add_argument("--by", required=required, help=by_help)
        q.add_argument("--model", default=None, help="the model that acts, when an agent does")

    def scope(q, help_="the study whose library it is (studies/STUDY-n); left out, your library (~/.science-factory/library)"):
        q.add_argument("--study", default=None, help=help_)
    def work(q, seed=False):
        q.add_argument("--passage", action="append", default=None, help=f"a passage relied on, its words as the work has them (at most {PASSAGE_WORDS}); repeatable")
        q.add_argument("--passage-at", dest="passage_at", action="append", default=None, help="where each passage is: a page or a section; one for each --passage")
        q.add_argument("--title", default=None, help="the title, when the DOI cannot be read or there is none")
        q.add_argument("--authors", default=None, help='the authors, "Family, Given; Family, Given", when the DOI cannot be read or there is none')
        q.add_argument("--year", type=int, default=None, help="the year it appeared, when the DOI cannot be read or there is none")
        q.add_argument("--where", default=None, help="where it appeared (a journal, its volume and pages), optional")
        q.add_argument("--doi", default=None, help="with a file: the work's DOI, when it has one")
        q.add_argument("--unpublished", action="store_true", help="with a file that has no DOI: the work is not published (its retraction cannot be asked)")
        q.add_argument("--stable-id", dest="stable_id", default=None, help="for unpublished work: a stable id (a handle, an arXiv id, a URL); a file's own checksum by default")
        if not seed:
            q.add_argument("--origin", default=None, help="left out, found (by an agent) or added (by a person, or told the agent)")
        q.add_argument("--told-by", dest="told_by", default=None, help="the scientist's name in words, when they asked the agent"
                       + (" (an agent seeds only on their word that the work is theirs)" if seed else " to add it"))
        q.add_argument("--in-words", dest="in_words", default=None, help="what the scientist said, in their own words")
        q.add_argument("--no-lookup", dest="no_lookup", action="store_true", help="do not ask for the DOI's record; the entry says it was not asked")
    q = lsub.add_parser("seed", allow_abbrev=False, description="one of your own works into your library, marked as yours, its full text kept there")
    q.add_argument("what_to_add", metavar="DOI|PDF|PATH", help="a DOI, or a file of the work (a PDF or a text); unpublished work with --unpublished")
    actor(q)
    work(q, seed=True)
    q.set_defaults(study=None, role=None, origin=None)
    q = lsub.add_parser("candidate", allow_abbrev=False, description="a claim, a method or a dataset of one of your own works, with its passage")
    q.add_argument("id", help="the seeded work's entry in your library")
    actor(q)
    q.add_argument("--kind", required=True, help="claim, method or dataset")
    q.add_argument("--says", required=True, help="the claim, the method or the dataset, in a sentence or two")
    q.add_argument("--at", required=True, help="where the passage is: a page or a section")
    q.add_argument("--text", required=True, help=f"the passage it is read from, its words as the work has them (at most {PASSAGE_WORDS})")
    q.add_argument("--product", default=None, help="a dataset: the product, as the provider names it")
    q.add_argument("--version", default=None, help="a dataset: its version or release, as the work gives it")
    q.add_argument("--from", dest="period_from", default=None, help="a dataset: the first of the period the work used (YYYY, YYYY-MM or YYYY-MM-DD)")
    q.add_argument("--until", dest="period_until", default=None, help="a dataset: the last of that period")
    q.add_argument("--region", default=None, help="a dataset: the region or site it covered (left out, every region counts)")
    q.add_argument("--code", default=None, help="a method: where its code is (a repository's address, or a path)")
    q = lsub.add_parser("confirm", allow_abbrev=False, description="the scientist's word that a candidate is right, told to the agent")
    q.add_argument("id", help="the seeded work's entry in your library")
    q.add_argument("candidate", help="the candidate, such as claim-1 or dataset-1")
    actor(q)
    q.add_argument("--told-by", dest="told_by", default=None, help="the scientist's name in words, as they gave it")
    q.add_argument("--in-words", dest="in_words", default=None, help="what the scientist said, in their own words")
    q.add_argument("--studies", default=None, help="a dataset: the folder of studies whose record it goes on, as working data already analysed (default: studies)")
    q.add_argument("--withdraw", action="store_true", help="the scientist takes a confirmed candidate back (a dataset leaves the working data already analysed); "
                   "the history keeps both, and a corrected one is a new candidate")
    q = lsub.add_parser("add", allow_abbrev=False, description="add a work: by its DOI, or a PDF or text of an unpublished work; the only way in")
    q.add_argument("what_to_add", metavar="DOI|PDF|PATH", help="a DOI (10.xxxx/..., doi:..., https://doi.org/...), or a file")
    scope(q)
    actor(q)
    q.add_argument("--role", default=None, help="in a study, the role proposed: " + ", ".join(LIBRARY_ROLES))
    q.add_argument("--kind", default=None, help="in a study, the kind of work, for the genre: " + ", ".join(LITERATURE_KINDS))
    q.add_argument("--product", default=None, help="a data citation: the product it cites, as the provider names it")
    q.add_argument("--found-at", dest="found_at", default=None, help="the address the work was found and read at (https://...)")
    q.add_argument("--read", default=None, help="how much of the work was read: " + ", ".join(READ_KINDS))
    work(q)
    q = lsub.add_parser("find", allow_abbrev=False, description="find the literature a paper of its genre needs: list what is expected, propose "
                                                               "works with a role and a passage each, and add them on the scientist's word")
    q.add_argument("--study", required=True, help="the study (studies/STUDY-n)")
    actor(q)
    q.add_argument("--list", action="store_true", help="write what the genre expects and what the library holds (literature-to-find.yaml)")
    q.add_argument("--file", default=None, help="the works proposed (YAML: products_used, works: [{kind, role, title, authors, year, url, passage, why}])")
    q.add_argument("--confirm", action="store_true", help="the works proposed added, on the scientist's word, with --told-by and --in-words")
    q.add_argument("--works", default=None, help="with --confirm: how many works the list the scientist saw held, so that their yes is to that list")
    q.add_argument("--leave-out", dest="leave_out", action="append", default=None, help="with --confirm: a proposed work the scientist did not want (its name); repeatable")
    q.add_argument("--answer", default=None, help="a flag the scientist answers, by its name (" + ", ".join(FLAG_NAMES) + "), with --told-by and --in-words")
    q.add_argument("--products", action="append", default=None, help="a data product the study used, as the scientist says (repeatable; the whole list, "
                   "in place of any earlier one), with --told-by and --in-words")
    q.add_argument("--no-products", dest="no_products", action="store_true", help="the scientist says the study used no data product with a citation of "
                   "its own (its own measurements, synthetic values), with --told-by and --in-words")
    q.add_argument("--told-by", dest="told_by", default=None, help="the scientist's name in words, as they gave it")
    q.add_argument("--in-words", dest="in_words", default=None, help="what the scientist said, in their own words")
    q.add_argument("--factory", default=str(FACTORY), help="the factory (default: factory/, this factory's own)")
    q = lsub.add_parser("list", allow_abbrev=False, description="both libraries: yours, and the study's")
    scope(q, "a study: its library is listed after yours")
    q.add_argument("--json", action="store_true", help="print both as JSON")
    q = lsub.add_parser("show", allow_abbrev=False, description="one entry in full")
    q.add_argument("id", help="the entry's id (its citation key), DOI or stable id")
    scope(q)
    q = lsub.add_parser("role", allow_abbrev=False, description="a work's role in a study: proposed by an agent, or confirmed as the scientist told the agent")
    q.add_argument("id", help="the entry's id")
    q.add_argument("role", help="one of " + ", ".join(LIBRARY_ROLES))
    scope(q, "the study (required)")
    actor(q)
    q.add_argument("--told-by", dest="told_by", default=None, help="the scientist's name in words, as they gave it: their confirmation")
    q.add_argument("--in-words", dest="in_words", default=None, help="what the scientist said, in their own words")
    q = lsub.add_parser("passage", allow_abbrev=False, description="a passage relied on, added to an entry")
    q.add_argument("id", help="the entry's id")
    scope(q)
    actor(q)
    q.add_argument("--at", required=True, help="where it is: a page or a section")
    q.add_argument("--text", required=True, help=f"its words as the work has them (at most {PASSAGE_WORDS})")
    q = lsub.add_parser("read", allow_abbrev=False, description="a later reading of a work of the study's library: how much was read, and where")
    q.add_argument("id", help="the entry's id")
    scope(q, "the study (required)")
    actor(q)
    q.add_argument("--read", required=True, help="how much of the work was read: " + ", ".join(READ_KINDS))
    q.add_argument("--found-at", dest="found_at", required=True, help="the address it was read at (https://...)")
    q = lsub.add_parser("check", allow_abbrev=False, description="every entry checked; each DOI's retraction status asked again where there is network")
    scope(q)
    actor(q)
    q.add_argument("--no-lookup", dest="no_lookup", action="store_true", help="ask no DOI again")
    p.set_defaults(fn=cmd_library)


# ---- what a plan and a paper draft take from the library ------------------------------------------------------------------------
def plan_published_problems(v, study=None) -> list:
    """A plan's `published`: each work named by its entry in the study's library, `{library: <id>, says: what it says that bears on
    the question}`, or one of {none_found: ...} and {no_search: ...}. With a study, each entry is in its library and not retracted."""
    if isinstance(v, dict) and len(v) == 1 and next(iter(v)) in common.PUBLISHED_NONE:
        return common.published_problems(v)
    shape = ("`published` names each work by its entry in the study's library, `{library: <id>, says: what it says that bears on the "
             "question}` (add a work with `uv run tools/sf.py library add <doi> --study <dir> ...`), or is one of {none_found: what was "
             "searched} and {no_search: that no search was to hand}")
    if not isinstance(v, list) or not v:
        return [shape]
    p = []
    for n, c in enumerate(v, 1):
        if not isinstance(c, dict) or set(c) != {"library", "says"}:
            return [f"citation {n}: " + shape]
        if len(str(c["says"] or "").split()) < 3:
            p.append(f"citation {n}: `says` says what the work says that bears on the question, in words")
        elif word_count(c["says"]) > SAYS_WORDS:
            p.append(f"citation {n}: `says` is a sentence or two, at most {SAYS_WORDS} words (a quotation belongs in a passage of the library)")
    if p or study is None:
        return p
    try:
        lib = Library.of_study(study.d)
        have = {e["id"]: e for e in lib.entries()}
    except Refused as r:
        return [str(r)]
    for n, c in enumerate(v, 1):
        unknown = works_cited_in(str(c["says"]), list(have.values()))[1]
        if unknown:
            p.append(f"citation {n}: `says` cites {', '.join(unknown)}, which names no entry of the study's library")
        e = have.get(str(c["library"]))
        if e is None:
            p.append(f"citation {n}: `{c['library']}` names no entry of the study's library ({lib.path}): add the work with "
                     "`sf.py library add`, then name its id")
        else:
            p += retraction_problems(e)
    return p


def published_in_words(plan: dict, study) -> list:
    """A plan's `published`, as Markdown lines for a person: each work from the study's library, with its link and what it says."""
    v = plan.get("published")
    if not isinstance(v, list):
        return common.published_lines(v)
    try:
        have = {e["id"]: e for e in Library.of_study(study.d).entries()}
    except Refused as r:
        return [f"The study's library cannot be read: {r}"]
    out = []
    for c in v:
        e = have.get(str((c or {}).get("library")))
        if e is None:
            out.append(f"- `{(c or {}).get('library')}`: no entry of the study's library")
            continue
        r = e.get("role") or {}
        out.append(f"- {cited_forms(e, list(have.values()))[0]}, {e['title']}, <{link_of(e) or e.get('stable_id')}>: {' '.join(str(c.get('says')).split())}"
                   + (f" (role: {r.get('is')}" + (", confirmed" if r.get("confirmed") else ", proposed") + f"; {retraction_words(e)})" if r else f" ({retraction_words(e)})"))
    return out


def study_library(study) -> list:
    return Library.of_study(study.d).entries()


def plan_cites(plan: dict) -> list:
    """The works the plan's `published` cites, by their library ids."""
    pub = plan.get("published")
    return [str(c["library"]) for c in pub if isinstance(c, dict) and c.get("library")] if isinstance(pub, list) else []


def published_ids(plan: dict) -> list:
    """The works the plan stands on: each its `published` cites, and each a rival's range is taken from (`from`, 0.60.0, the review's L2),
    asked again for a retraction before the request and at the registration."""
    return list(dict.fromkeys(plan_cites(plan) + [str(r["from"]) for r in rivals_of(plan) if is_text(r.get("from"))]))


def ask_published_retractions(study, by: str) -> list:
    """Before a request to register: each work the plan cites asked again, the answer recorded in the study's library (and its log);
    returns the works that could not be asked, in words. Nothing is asked when the plan cites none."""
    ids = published_ids(study.plan()) if study.plan_path.is_file() else []
    if not ids:
        return []
    with contextlib.suppress(Refused):
        return ask_retractions(Library.of_study(study.d), set(ids), by, study.model)
    return []


def retracted_now(study, plan: dict) -> list:
    """At the registration: each work the plan cites with a DOI asked again, nothing written; a work Crossref now says is retracted is a
    problem. A DOI that cannot be asked is no problem here: the request shows each work's status with the date of its last check."""
    ids = set(published_ids(plan))
    if not ids:
        return []
    try:
        entries = study_library(study)
    except Refused:
        return []
    out = []
    for e in entries:
        if e["id"] in ids and e.get("doi"):
            meta, _ = read_doi(e["doi"])
            if meta and meta["retraction"]["status"] == RETRACTED:
                out.append(f"{e['id']}, which the plan " + ("cites" if e["id"] in plan_cites(plan) else "takes a rival's range from")
                           + f", is retracted ({meta['retraction']['how']}, asked now)")
    return out


def library_since_registration(study, ev: list) -> list:
    """For the request to sign off: every change to the study's library after the registration, from the study log, then each work's
    role not yet confirmed and each work relied on whose retraction status is not checked; or a line saying there is none."""
    reg = next((e for e in reversed(ev) if e["kind"] == "registration.recorded"), None)
    out = [f"- {e['at'][:10]}, {e['actor']}: {e['data'].get('what')}" for e in ev if e["kind"] == LIBRARY_EVENT and reg and e["seq"] > reg["seq"]]
    out = (["Changes to the study's library after the registration, as the study log records them:"] + out) if out else [
        "The study log records no change to the study's library after the registration."]
    try:
        entries = study_library(study)
    except Refused as r:
        return out + [f"The study's library does not hold up: {r}"]
    open_roles = [f"{e['id']} ({(e.get('role') or {}).get('is')})" for e in entries if e.get("role") and not e["role"].get("confirmed")]
    unchecked = [f"{e['id']} ({retraction_words(e)})" for e in entries if (e.get("role") or {}).get("is") in RELIED_ON
                 and (e.get("retraction") or {}).get("status") != NOT_RETRACTED]
    if open_roles:
        out.append("Roles proposed and not yet confirmed by you: " + ", ".join(open_roles) + ".")
    if unchecked:
        out.append("Works the analysis relied on whose retraction status is not checked: " + ", ".join(unchecked) + ".")
    return out
