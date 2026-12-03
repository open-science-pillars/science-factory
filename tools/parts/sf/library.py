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
PASSAGE_WORDS = 60  # a passage is short: a repository holds located passages, never a full text
RETRACTED, NOT_RETRACTED, RETRACTION_NOT_CHECKED = "retracted", "not retracted", "not checked"
RETRACTION_KINDS = ("retraction", "withdrawal", "removal")  # Crossref's `updated-by` types that take a work back
DOI_FORM = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/\S+)$", re.I)
TEXT_SUFFIXES = (".txt", ".md", ".tex")
DOI_API = "https://api.crossref.org/works/"
DOI_FETCH = None  # the self-test's stand-in for the network: a function (doi) -> Crossref's JSON, or raising OSError


def your_library() -> Path:
    """Your library's folder: library/ in your own folder of the factory (the settings' `you` layer)."""
    return settings_tool().home_folder() / "library"


def passage_sha(text: str) -> str:
    return sha_text(" ".join(str(text or "").split()))


def norm_doi(s) -> str | None:
    m = DOI_FORM.match(str(s or "").strip())
    return m.group(1).rstrip(".").lower() if m else None


def entries_sha(entries: list) -> str:
    return sha_text(json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


class Library:
    """One library file: the study's (studies/STUDY-n/library.yaml) or yours (library/library.yaml in your own folder)."""

    def __init__(self, path: Path, scope: str):
        self.path, self.scope = Path(path), scope

    @staticmethod
    def of_study(study_dir) -> "Library":
        return Library(Path(study_dir) / LIBRARY_FILE, "the study's")

    @staticmethod
    def yours() -> "Library":
        return Library(your_library() / LIBRARY_FILE, "your")

    def name(self) -> str:
        return f"{self.scope} library ({self.path})"

    def entries(self) -> list:
        """The entries, refused when the file is malformed or was edited by hand (its checksum is not the one the tool wrote)."""
        if not self.path.is_file():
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
        return data["entries"]

    def save(self, entries: list) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        head = ("# The works this study uses, written by `uv run tools/sf.py library` only (docs/LIBRARY.md): metadata and short located\n"
                "# passages, never a full text. An edit by hand is seen by its checksum (`written`) and refused.\n") if self.scope == "the study's" else (
                "# Your library, written by `uv run tools/sf.py library` only (docs/LIBRARY.md). Full texts stay beside it, on this machine.\n")
        body = {"schema": LIBRARY_SCHEMA, "written": entries_sha(entries), "entries": entries}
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


# ---- reading a DOI --------------------------------------------------------------------------------------------------------------
def crossref_json(doi: str) -> dict:
    """Crossref's record of a DOI, asked over https (the agent proxy's CA bundle is the environment's); raises OSError when it
    cannot be read: no network, the host refused, or no such DOI."""
    if DOI_FETCH is not None:
        return DOI_FETCH(doi)
    req = urllib.request.Request(DOI_API + urllib.parse.quote(doi, safe="/:;()"),
                                 headers={"Accept": "application/json", "User-Agent": "science-factory-library/1 (sf.py library)"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        raise OSError(" ".join(str(getattr(e, "reason", None) or e).split())[:160])


def from_crossref(doc: dict) -> dict:
    """What an entry takes from Crossref's record: the title, the authors (Family, Given), the year, where it appeared, and whether
    a notice takes the work back (`updated-by` a retraction, withdrawal or removal, or a title that says it is retracted)."""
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
    where = " ".join(str(x) for x in [(m.get("container-title") or [""])[0], m.get("volume"), m.get("article-number") or m.get("page")] if x)
    notices = [u for u in m.get("updated-by") or [] if str(u.get("type") or "").lower() in RETRACTION_KINDS]
    retracted = bool(notices) or bool(re.match(r"(?i)\s*(retracted|withdrawn)\b", title))
    return {"title": title, "authors": authors, "year": year, "where": where or None,
            "retraction": {"status": RETRACTED if retracted else NOT_RETRACTED, "checked": now()[:10],
                           "how": "Crossref's record of the DOI" + (f": a {notices[0].get('type')} notice, {notices[0].get('DOI')}" if notices else
                                                                    ": no notice takes it back")}}


def read_doi(doi: str) -> tuple:
    """(what Crossref says, None) or (None, why it could not be read)."""
    try:
        return from_crossref(crossref_json(doi)), None
    except OSError as e:
        return None, str(e) or "no answer"


# ---- an entry -------------------------------------------------------------------------------------------------------------------
def entry_key(authors: list, year, taken: set) -> str:
    """The entry's id, which is its citation key: the first author's family name and the year (foster2011), a letter added on a clash."""
    first = str((authors or ["work"])[0])
    fam = first.split(",")[0] if "," in first else (first.split() or ["work"])[-1]
    base = (re.sub(r"[^a-z]", "", fam.lower()) or "work") + str(year or "")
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
    installed; None when your library holds no text of it."""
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
        done = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        return done.stdout if done.returncode == 0 else None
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


def cited_forms(e: dict) -> tuple:
    """(in a sentence, in parentheses): Foster and Rahmstorf (2011), (Foster and Rahmstorf, 2011); three or more authors are the
    first with et al."""
    fams = [a.split(",")[0].strip() if "," in a else a.split()[-1] for a in e.get("authors") or []]
    who = (fams[0] if len(fams) == 1 else f"{fams[0]} and {fams[1]}" if len(fams) == 2 else f"{fams[0]} et al." if fams else e.get("title") or e["id"])
    year = e.get("year") or "n.d."
    return f"{who} ({year})", f"({who}, {year})"


def link_of(e: dict) -> str | None:
    return f"https://doi.org/{e['doi']}" if e.get("doi") else (e.get("stable_id") if re.match(r"https?://", str(e.get("stable_id") or "")) else None)


def entry_line(e: dict, scope: str) -> str:
    text, _ = cited_forms(e)
    r = e.get("role") or {}
    role = ""
    if r:
        c = r.get("confirmed")
        role = f"; role {r.get('is')}, " + (f"confirmed (standing: {c.get('standing')}, by {c.get('told_by')})" if c else f"proposed by {r.get('proposed', {}).get('by')}, not confirmed")
    ret = e.get("retraction") or {}
    return (f"- {e['id']} ({scope}): {text}, {e.get('title')}. {link_of(e) or e.get('stable_id') or ''}; {ORIGINS.get((e.get('origin') or {}).get('kind'), '?')}"
            f"{role}; {len(e.get('passages') or [])} passage(s); {ret.get('status')}" + (f" (checked {ret['checked']})" if ret.get("checked") else ""))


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
        if len(t.split()) > PASSAGE_WORDS:
            raise Refused(f"a passage is short: at most {PASSAGE_WORDS} words, located (this one has {len(t.split())}). A repository holds "
                          "located passages, never a full text")
        out.append({"at": loc, "text": t, "sha256": passage_sha(t)})
    return out


def cmd_library(a) -> int:
    return {"add": library_add, "list": library_list, "show": library_show, "role": library_role, "passage": library_passage,
            "check": library_check}[a.what](a)


def library_add(a) -> int:
    """The one way in: a work by its DOI, or a file (a PDF or a text) for unpublished work, with its origin, its metadata read from the
    DOI where there is network (and where there is none, that it could not be), its passages and, in a study, its proposed role."""
    lib, study = library_scope(a)
    model = actor_for_library(a, study)
    told_by, in_words = told_words(a)
    if getattr(a, "origin", None) not in (None, *ORIGINS):
        raise Refused("--origin is one of " + ", ".join(ORIGINS))
    if getattr(a, "origin", None) == "seeded":
        raise Refused("a work seeded from the scientist's own work enters through `library seed`, a later round of the factory; add it as found or added")
    what = str(a.what_to_add).strip()
    doi, src = norm_doi(what), None
    if not doi:
        src = Path(what).expanduser()
        if not src.is_file():
            raise Refused(f"`{what}` is neither a DOI (10.xxxx/...) nor a file: add a work by its DOI, or a PDF or a text of an unpublished one")
        doi = norm_doi(a.doi) if getattr(a, "doi", None) else None
        if getattr(a, "doi", None) and not doi:
            raise Refused(f"`--doi {a.doi}` is not a DOI (10.xxxx/...)")
    file_sha = sha_file(src) if src else None
    stable = " ".join(str(getattr(a, "stable_id", None) or "").split()) or (f"sha256:{file_sha}" if src and not doi else None)
    if not doi and not stable:
        raise Refused("a work without a DOI has another stable id (`--stable-id`: a handle, an arXiv id, a URL that will not move)")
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
    elif doi:
        why_not = "not asked (--no-lookup)"
    given = {"title": " ".join(str(getattr(a, "title", None) or "").split()) or None, "authors": authors_of(getattr(a, "authors", None)),
             "year": getattr(a, "year", None), "where": " ".join(str(getattr(a, "where", None) or "").split()) or None}
    if meta:
        source = {"from": "the DOI, read from Crossref", "at": now()[:10]}
        differ = [k for k in ("title", "year") if given[k] and str(given[k]).lower() != str(meta[k]).lower()]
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
                      "how": (f"the DOI could not be read: {why_not}" if doi else "an unpublished work has no DOI to ask")}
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
             "year": fields["year"], "where": fields.get("where"), "metadata": source}
    kind = "added" if (told_by or str(a.by).startswith("human:")) else "found"
    if getattr(a, "origin", None) and a.origin != kind:
        raise Refused(f"the origin is {ORIGINS[kind]} here: " + ("a work the scientist asked for is added with --told-by and --in-words"
                                                               if kind == "found" else "a work a person adds, or asks for, is added by the scientist"))
    entry["origin"] = {"kind": kind, "in_words": ORIGINS[kind], "by": a.by, **({"model": model} if model else {}), "at": now(),
                       **({"told_by": told_by, "said": in_words, "standing": TOLD} if told_by else {})}
    entry["passages"] = passages_given(a)
    if study is not None:
        entry["role"] = {"is": roles, "proposed": {"role": roles, "by": a.by, **({"model": model} if model else {}), "at": now()}, "confirmed": None}
    entry["retraction"] = retraction
    kept = None
    if src:  # a full text stays on this machine, in your library, never in a repository
        kept = keep_full_text(src, entry, file_sha)
    entry["full_text"] = ({"in_your_library": True, "file": kept, "sha256": file_sha} if kept else
                          {"in_your_library": bool(mine and (mine.get("full_text") or {}).get("in_your_library")), "sha256": file_sha})
    problems = passage_problems(entry) if entry["passages"] else []
    if problems:
        raise Refused("; ".join(problems) + ". Nothing was added")
    lib.save(have + [entry])
    said = ("read from the DOI" if meta else f"the DOI could not be read ({why_not}), so as given" if doi and not mine
            else "from your library" if mine else "as given; an unpublished work has no DOI to ask")
    print(f"added to {lib.name()}: {entry['id']}, {cited_forms(entry)[0]}, {entry['title']} ({ORIGINS[kind]}; metadata {said}; "
          f"retraction {retraction['status']}" + (f" on {retraction['checked']}" if retraction.get("checked") else "") + ")"
          + (f"; role {roles}, proposed by {a.by}, for the scientist to confirm" if study is not None else "")
          + (f"; {len(entry['passages'])} passage(s)" if entry["passages"] else "")
          + ("; its full text is kept in your library, on this machine" if kept else ""))
    return 0


def keep_full_text(src: Path, entry: dict, sha: str) -> str | None:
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
                                "full_text": {"in_your_library": True, "file": rel, "sha256": sha}}])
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
    problems = passage_problems(trial)
    if problems:
        raise Refused("; ".join(problems) + ". Nothing was added")
    e["passages"] = trial["passages"]
    lib.save(entries)
    print(f"passage added to {a.id} in {lib.name()}: {new['at']}, checksum {new['sha256'][:12]}")
    return 0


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
    r = e.get("role") or {}
    if told_by:
        r = {"is": a.role, "proposed": r.get("proposed"), "confirmed": {"role": a.role, "standing": TOLD, "told_by": told_by, "said": in_words,
                                                                         "by": a.by, "model": model, "at": now()}}
        said = f"{a.id} is {a.role}, as {told_by} told the agent (standing: {TOLD})"
    else:
        if (r.get("confirmed") or {}).get("role"):
            raise Refused(f"{r['confirmed'].get('told_by') or 'the scientist'} confirmed {a.id} as {r['confirmed']['role']}: an agent proposes no other role over "
                          "it; a change is the scientist's word, told to the agent (--told-by, --in-words)")
        r = {"is": a.role, "proposed": {"role": a.role, "by": a.by, "model": model, "at": now()}, "confirmed": None}
        said = f"{a.id} proposed as {a.role} by {a.by}, for the scientist to confirm"
    e["role"] = r
    lib.save(entries)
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
        print(entry_line(e, "yours"))
    if theirs is not None:
        print(f"The study's library ({Library.of_study(Study(a.study).d).path}): " + (f"{len(theirs)} work(s)" if theirs else "empty"))
        for e in theirs:
            print(entry_line(e, "the study's"))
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
    """Every entry checked: the file as the tool wrote it, each passage's checksum and, where your library holds the text, the passage
    in it; with network, each DOI's retraction status asked again and recorded with the date. Refused when any fails."""
    lib = Library.of_study(Study(a.study).d) if getattr(a, "study", None) else Library.yours()
    entries = lib.entries()
    asked = 0
    for e in entries:
        if e.get("doi") and not getattr(a, "no_lookup", False):
            meta, why = read_doi(e["doi"])
            if meta:
                e["retraction"] = meta["retraction"]
                asked += 1
            else:
                print(f"note: {e['id']}: the DOI could not be read ({why}); its retraction status stays as checked on "
                      f"{(e.get('retraction') or {}).get('checked') or 'no date'}", file=sys.stderr)
    if asked:
        lib.save(entries)
    problems = [q for e in entries for q in passage_problems(e) + retraction_problems(e)]
    if problems:
        raise Refused(f"{lib.name()}: " + "; ".join(problems))
    print(f"{lib.name()}: {len(entries)} work(s) check out" + (f"; {asked} DOI(s) asked again for retraction" if asked else "; no DOI asked again"))
    return 0


def build_library_parser(p, by_help: str) -> None:
    """`sf.py library add|list|show|role|passage|check`, under the parser sf.py made for `library`."""
    lsub = p.add_subparsers(dest="what", required=True, metavar="<add|list|show|role|passage|check>")

    def actor(q, required=True):
        q.add_argument("--by", required=required, help=by_help)
        q.add_argument("--model", default=None, help="the model that acts, when an agent does")

    def scope(q, help_="the study whose library it is (studies/STUDY-n); left out, your library (~/.science-factory/library)"):
        q.add_argument("--study", default=None, help=help_)
    q = lsub.add_parser("add", allow_abbrev=False, description="add a work: by its DOI, or a PDF or text of an unpublished work; the only way in")
    q.add_argument("what_to_add", metavar="DOI|PDF|PATH", help="a DOI (10.xxxx/..., doi:..., https://doi.org/...), or a file")
    scope(q)
    actor(q)
    q.add_argument("--role", default=None, help="in a study, the role proposed: " + ", ".join(LIBRARY_ROLES))
    q.add_argument("--passage", action="append", default=None, help=f"a passage relied on, its words as the work has them (at most {PASSAGE_WORDS}); repeatable")
    q.add_argument("--passage-at", dest="passage_at", action="append", default=None, help="where each passage is: a page or a section; one for each --passage")
    q.add_argument("--title", default=None, help="the title, when the DOI cannot be read or there is none")
    q.add_argument("--authors", default=None, help='the authors, "Family, Given; Family, Given", when the DOI cannot be read or there is none')
    q.add_argument("--year", type=int, default=None, help="the year it appeared, when the DOI cannot be read or there is none")
    q.add_argument("--where", default=None, help="where it appeared (a journal, its volume and pages), optional")
    q.add_argument("--doi", default=None, help="with a file: the work's DOI, when it has one")
    q.add_argument("--stable-id", dest="stable_id", default=None, help="for unpublished work: a stable id (a handle, an arXiv id, a URL); a file's own checksum by default")
    q.add_argument("--origin", default=None, help="left out, found (by an agent) or added (by a person, or told the agent)")
    q.add_argument("--told-by", dest="told_by", default=None, help="the scientist's name in words, when they asked the agent to add it")
    q.add_argument("--in-words", dest="in_words", default=None, help="what the scientist said, in their own words")
    q.add_argument("--no-lookup", dest="no_lookup", action="store_true", help="do not ask for the DOI's record; the entry says it was not asked")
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
    q = lsub.add_parser("check", allow_abbrev=False, description="every entry checked; each DOI's retraction status asked again where there is network")
    scope(q)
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
    if p or study is None:
        return p
    try:
        lib = Library.of_study(study.d)
        have = {e["id"]: e for e in lib.entries()}
    except Refused as r:
        return [str(r)]
    for n, c in enumerate(v, 1):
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
        out.append(f"- {cited_forms(e)[0]}, {e['title']}, <{link_of(e) or e.get('stable_id')}>: {' '.join(str(c.get('says')).split())}"
                   + (f" (role: {r.get('is')}" + (", confirmed" if r.get("confirmed") else ", proposed") + ")" if r else ""))
    return out


def study_library(study) -> list:
    return Library.of_study(study.d).entries()
