#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""knowledge: the deterministic helpers of the knowledge loop.

A knowledge base is reached as a wiki: a directory of Markdown pages that
agents read as files, or through the two read-only tools
`openwiki_search` and `openwiki_read` (wiki_server.py, beside this file,
serves them from the search below). This tool adds no store and runs no
language model: the agents do the reading and the drafting, and a
person signs.

  about          before work: list the pages that bear on a question, each
                 with its status and who signed it, so the work starts from
                 what is known, pitfalls included. With --drafts it also
                 lists the pages waiting in a queue, marked as drafts. A
                 page is listed when it shares two or more words with the
                 question and scores near the best match (a word most of
                 the wiki uses counts for little), when a listed page links
                 to it, or when it is filed against a listed page. A page
                 with tags is matched on its tags, name, title and
                 description; a plain page on its name, title and text.
  check-drafts   after work: apply the rules of a queue to drafted pages. A
                 draft is refused when it is not at status draft, carries
                 any signature, has no sources, does not say what it was
                 drafted from, is a finding, or bears on the same subject as
                 a page already in the wiki without saying how it relates to
                 it, or names as a source a path where no file is. With
                 --checker it also runs the checker of the knowledge format,
                 a program whoever keeps the format provides (such as
                 check_okf_v02.py), on the queue and refuses what that
                 refuses. A checker is a program, so it is
                 run only when the checksum of the file named is pinned in
                 factory/checkers.yaml; any other file is refused and not
                 run, and the bytes that were checked are the bytes that
                 run. Writes the queue's index for the steward.
  request-acceptance  an agent writes the request to accept drafts into
                 the wiki (acceptance-request/ beside the queue); nothing enters it
  check-request  does that request still match the drafts? its required check
  accept         the steward's act: the merge of that request, recorded by the
                 job that follows it (--record-merge, as platform:github), which
                 moves each page into the wiki with a `verified` event that stands
                 `merge found, people not verified`; typed, it is practice
  verify-acceptance  ask the platform who approved; on its `verified` each page
                 is signed by those accounts, with the platform as the source
  selftest       the tool tests itself (with --checker, the parts that need
                 the format's checker too)

A wiki page is working memory, and may be a draft. What counts as signed
is decided by the page's own signature lines, which only a person adds:
either a `verified` event by a person in the page's front matter (the
Open Knowledge Format), or a line in the page of the form
`Signed-by: human:<id>, <date>`. Nothing in this package writes either,
and a draft that arrives with one is refused. A page's status is its
front matter `status`, or a line `Status: <word>`, or nothing.

Which part of this is whose. The wiki's form is OpenWiki's, which is
the Open Knowledge Format v0.2, a form other knowledge bases share: a directory (`openwiki/` in a repository) of Markdown pages, each
with front matter carrying a non-empty `type` and, where present,
`generated`, `sources`, `verified`, `status` and `stale_after`; `index.md`
and `log.md` reserved; `quickstart.md` to start from; `INSTRUCTIONS.md`
the owner's brief; and files whose names begin with a dot, which belong to
the tool that manages the wiki and are neither read nor written here.
This follows the OpenWiki repository's README as it was read on 2026-11-25
and relayed to the agent that built this; it was not run against the
OpenWiki tool. This tool reads that form and is forgiving beyond it: a
page with no front matter is still read, as working memory. What is this
project's own, laid on top: the matching rules, the rule that only a page
signed by a person is established, the queue of drafts outside the wiki
(agents never write into the wiki), the `Signed-by` line for a page
without front matter. (An `import` command, which copied another base's pages into a wiki, was removed at
definition 0.27.0: nothing used it, and a base is now taken by reference, `tools/extensions.py`.)

What the overlap check is, and is not. It finds a draft that shares a name,
a title, or several specific tags with a page in the wiki. It cannot read
meaning, so it cannot find a contradiction: it makes the draft say how it
relates to each page it overlaps (extends, narrows, corrects or contradicts
it, or stands beside it: the same subject, another point, no conflict), and
a draft that says `contradicts` is listed first for the steward. A draft
that would only repeat a page (`duplicates`) is refused: the note is linked
to the page instead.

Usage: knowledge.py about --question "..." --wiki DIR [--drafts DIR]
       knowledge.py check-drafts --queue DIR --wiki DIR [--checker FILE]
       knowledge.py selftest [--checker FILE]
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402
import importlib.util  # noqa: E402


HERE = Path(__file__).resolve().parent
common = neighbour("common")  # what the tools share: checksums, the words of a refusal inside a look
CHECKERS = HERE.parent / "factory" / "checkers.yaml"  # the checkers check-drafts will run, each pinned by checksum
ADDRESS = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")  # a source that is written as an address and not as a path
HTTPS = re.compile(r"https://(?=[^/]{4,253}(?:/|$))(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}(?::\d+)?(?:[/?#]\S*)?", re.I)
DOI = re.compile(r"doi:10\.\d{4,9}/\S+", re.I)
NOT_CONCEPTS = ("index.md", "log.md", "DIGEST.md", "README.md", "INSTRUCTIONS.md", "EVIDENCE.md")  # reserved documents, not pages (EVIDENCE.md: a request's)
HEADING = re.compile(r"^#\s+(.+?)\s*$", re.M)
SIGNED_LINE = re.compile(r"^Signed-by:\s*(human:[A-Za-z0-9_.@/-]+)(?:[,\s]+(\S+))?", re.M)
STATUS_LINE = re.compile(r"^Status:\s*([A-Za-z-]+)", re.M)
WORD = re.compile(r"[a-z0-9]+")
STOP = set("""a about above after again all also an and any are as at be because been before being below between both but by can could
did do does doing down during each few for from further had has have having he her here hers him his how i if in into is it its
just me more most my no nor not now of off on once only or other our out over own same she should so some such than that the
their them then there these they this those through to too under until up very was we well were what when where which while who
whom why will with would you your much many good bad""".split())
RELATIONS = ("extends", "narrows", "corrects", "contradicts", "beside", "duplicates")
MD_PATH = re.compile(r"[\w./-]+\.md")
GENERIC_SHARE = 0.25   # a tag carried by more than this share of a bundle says nothing about a subject
# Words that name no subject on their own: a page that shares only these with a question (a record, a year) is not about
# it. Found by the first real run, where a question about a temperature record found the example's sensor record.
PLAIN = set("record records data dataset datasets year years month months day days time times series value values number "
            "numbers file files show shows".split())
KEEP_SHARE = 0.3       # a page is listed when it scores at least this share of the best match
SHARED_TAGS = 3        # this many specific tags in common is the same subject


class Refused(Exception):
    pass


sha_file = common.sha_file


def front_matter(path: Path) -> tuple:
    """(the front matter as a mapping or None, the body)."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None, text
    lines = text.split("\n")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            try:
                fm = yaml.safe_load("\n".join(lines[1:i])) or {}
            except yaml.YAMLError:
                return None, text
            return (fm if isinstance(fm, dict) else None), "\n".join(lines[i + 1:])
    return None, text


def events_of(fm: dict) -> list:
    v = fm.get("verified")
    return [e for e in (v if isinstance(v, list) else [v] if v else []) if isinstance(e, dict)]


FENCE = re.compile(r"^(`{3,}|~{3,})")
NO_STEWARD_LIST = "not checked against any steward list"  # said beside a signer wherever no list of stewards is read (A6-11)


# HTML elements whose text Markdown shows as code, or never shows as text at all: a line inside one is an example or a program,
# never a signature (A7-03). Each is taken out from its opening tag to its closing tag, or to the page's end when it is not closed.
CODE_ELEMENTS = re.compile(r"(?is)<(pre|code|samp|kbd|tt|var|xmp|listing|plaintext|script|style|textarea|template|noscript|math|svg)"
                           r"(?=[\s/>])[^>]*>.*?(</\1\s*>|$)")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)((?:(?!\n[ \t]*\n).)+?)(?<!`)\1(?!`)", re.S)  # a code span, within one paragraph


def signature_text(body: str) -> str:
    """The part of a page's body where a signature line may stand: plain text outside every fenced code block (``` or ~~~,
    closed by the same run or a longer one, or by the page's end), every HTML comment, every HTML element Markdown shows as
    code or does not show as text (<pre>, <code>, <script>, <style> and the like, closed or not, A7-03) and every code span. A
    line quoted in any of them is an example of the format, never a signature (A6-11). A `Signed-by:` line stands at the start
    of its line, unindented, so no line of an indented code block (four spaces or a tab) can be one."""
    body = re.sub(r"(?s)<!--.*?(-->|$)", "", body or "")
    out, fence = [], None
    for ln in body.split("\n"):
        m = FENCE.match(ln.lstrip(" ")) if len(ln) - len(ln.lstrip(" ")) <= 3 else None
        if fence is None and m:
            fence = m.group(1)
            continue
        if fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not ln.strip()[len(m.group(1)):].strip():
                fence = None
            continue
        out.append(ln)
    text = "\n".join(out)
    while True:  # an element inside another, or a comment opened inside an element, is taken out with what holds it
        shorter = CODE_ELEMENTS.sub("", CODE_SPAN.sub("", text))
        if shorter == text:
            return text
        text = shorter


def signed_by(fm: dict, body: str = "") -> tuple:
    """(signed?, the people who signed). Signed means the page's own signature lines name a person: a `verified` event by a
    person in its front matter, or a `Signed-by: human:<id>` line at the start of a line of the page's plain text (see
    `signature_text`: outside code blocks, code spans, comments and HTML elements shown as code, A7-03). A page whose status is `draft` is never signed, whatever it carries (a draft carries no signature, A6-11)."""
    if str(status_of(fm or {}, signature_text(body)) or "").strip().casefold() == "draft":
        return False, []
    people = [str(e["by"]) for e in events_of(fm or {}) if str(e.get("by", "")).startswith("human:")]
    people += [m.group(1) for m in SIGNED_LINE.finditer(signature_text(body))]
    return bool(people), people


def status_of(fm: dict, body: str = ""):
    if (fm or {}).get("status"):
        return fm["status"]
    m = STATUS_LINE.search(signature_text(body))
    return m.group(1) if m else None


def title_of(p: Path, fm: dict, body: str) -> str:
    if (fm or {}).get("title"):
        return str(fm["title"])
    m = HEADING.search(body or "")
    return m.group(1) if m else p.stem.replace("-", " ")


def words(text) -> set:
    return {w for w in WORD.findall(str(text or "").casefold()) if len(w) > 2 and w not in STOP}


def concepts(root: Path) -> list:
    """Every page under a wiki or a queue: (path, front matter or an empty mapping, body). A page needs no front matter."""
    out = []
    for p in sorted(Path(root).rglob("*.md")):
        if p.name in NOT_CONCEPTS or any(part.startswith(".") for part in p.relative_to(root).parts):
            continue
        fm, body = front_matter(p)
        out.append((p, fm or {}, body))
    return out


def shown(root: Path, p: Path) -> str:
    """A concept's path as people cite it: the repository, the bundle folder, the path below it."""
    root = Path(root).resolve()
    return (Path(root.parent.name) / root.name / p.resolve().relative_to(root)).as_posix()


def tags_of(fm: dict) -> set:
    t = (fm or {}).get("tags")
    return {str(x).casefold() for x in t} if isinstance(t, list) else set()


def subject_of(p: Path, fm: dict, body: str) -> set:
    """What a page is about, for the overlap check: its tags, or for a plain page the words of its title."""
    return tags_of(fm) or words(title_of(p, fm, body))


def links_of(p: Path, fm: dict, body: str, root: Path) -> set:
    """The concepts one concept points at: its `dataset`, and every .md path its body names that exists in the bundle."""
    out, root = set(), Path(root).resolve()
    for ref in [str(fm.get("dataset") or "")] + MD_PATH.findall(body):
        if not ref:
            continue
        for base in (p.parent, root, root.parent):
            q = (base / ref).resolve()
            if q.is_file() and q.is_relative_to(root) and q != p.resolve():
                out.add(q)
                break
    return out


def extensions_module():
    """tools/extensions.py, from beside this file: where a knowledge base came from (a vendored copy's record)."""
    return neighbour("extensions")


def bases_of(factory: Path) -> list:
    """The folders of every knowledge base a definition declares, this repository's own first (tools/extensions.py)."""
    ext = extensions_module()
    try:
        spec = ext.load_yaml((Path(factory) / "factory.yaml").read_text(encoding="utf-8")) or {}
    except Exception:  # noqa: BLE001  the validator says what is wrong with an unreadable definition
        spec = {}
    own = (spec.get("knowledge") or {}).get("own") if isinstance(spec, dict) and isinstance(spec.get("knowledge"), dict) else None
    why = ext.own_base_problem(own, Path(factory).resolve().parent) if own is not None else None
    if why:  # A6-03: never served, never searched
        raise Refused(f"factory.yaml's knowledge.own `{own}` is not a knowledge base: {why}")
    found = ext.knowledge_bases(Path(factory))
    missing = [b["name"] for b in found if b.get("absent") or not Path(b["path"]).is_dir()]
    if missing:
        raise Refused(f"the definition declares the knowledge base(s) {', '.join(missing)}, and there is no folder for them here: "
                      "run `uv run tools/extensions.py fetch` for a referenced base")
    return [Path(b["path"]) for b in found]


def about(question: str, bundles: list, drafts: list | None = None, tags: list | None = None, limit: int = 12) -> list:
    """The concepts that bear on a question, best match first, then the concepts those link to. Each says which base it
    came from, at which commit, and who signed it there: a page's signature is its own lines in that base, so a page signed
    in one base is never shown as signed in another."""
    asked = words(question) | {str(t).casefold() for t in tags or []}
    if not asked:
        raise Refused("the question has no words to search by")
    found = []
    for root, queued in [(Path(b), False) for b in bundles] + [(Path(d), True) for d in drafts or []]:
        if not Path(root).is_dir():
            raise Refused(f"{root} is not a directory")
        entries = concepts(root)
        base = extensions_module().base_info(root) if not queued else {"name": Path(root).name, "kind": "queue", "source": "a queue of drafts", "commit": None}
        by_path = {p.resolve(): (p, fm, body) for p, fm, body in entries}
        fields = {p.resolve(): (("tags", tags_of(fm), 3), ("name", words(p.stem.replace("-", " ")), 2), ("title", words(title_of(p, fm, body)), 2),
                                ("description", words(fm.get("description")), 1),
                                ("text", set() if tags_of(fm) else words(body), 1)) for p, fm, body in entries}
        seen_in = {w: sum(1 for f in fields.values() if any(w in got for _, got, _ in f)) for w in asked}
        rare = {w: math.log((len(entries) + 1) / (n + 1)) + 0.1 for w, n in seen_in.items()}  # a word half the bundle uses says little
        hits = {}
        for q, f in fields.items():
            why = [(label, sorted(got & asked), weight * sum(rare[w] for w in got & asked)) for label, got, weight in f if got & asked]
            distinct = set().union(*[set(got) for _, got, _ in why]) if why else set()
            if len(distinct) >= min(2, len(asked)) and (distinct - PLAIN or not asked - PLAIN):  # one shared word is a coincidence;
                # two is a subject, unless every word shared is one that names no subject
                hits[q] = (round(sum(w for _, _, w in why), 2), "; ".join(f"{label}: {', '.join(got)}" for label, got, _ in why))
        best = max((v[0] for v in hits.values()), default=0)
        hits = {q: v for q, v in hits.items() if v[0] >= KEEP_SHARE * best}
        top = dict(sorted(hits.items(), key=lambda kv: (-kv[1][0], str(kv[0])))[:limit])
        linked = {}
        for q in top:
            p, fm, body = by_path[q]
            for target in links_of(p, fm, body, root):
                if target in by_path and target not in top:
                    linked.setdefault(target, (0, f"linked from {p.name}"))
        for p, fm, body in entries:  # a pitfall filed against a dataset in play bears on the question whatever its words
            ref = str(fm.get("dataset") or "")
            target = (p.parent / ref).resolve() if ref else None
            if target in top and p.resolve() not in top:
                linked.setdefault(p.resolve(), (0, f"its dataset is {target.name}"))
        for q, (score, why) in {**top, **linked}.items():
            p, fm, body = by_path[q]
            signed, people = signed_by(fm, body)
            at = next((str(e.get("at")) for e in events_of(fm) if str(e.get("by", "")).startswith("human:")), None)
            told = next((e for e in events_of(fm) if e.get("route") == "told-the-agent" and e.get("told_by")), None)
            found.append({"accepted_told_by": told.get("told_by") if told else None,"path": shown(root, p), "file": str(p.resolve()), "sha256": sha_file(p), "type": fm.get("type") or "page",
                          "title": title_of(p, fm, body), "status": status_of(fm, body), "signed": signed, "signed_by": people, "signed_at": at,
                          "generated_by": (fm.get("generated") or {}).get("by") if isinstance(fm.get("generated"), dict) else None,
                          "severity": fm.get("severity"), "stale_after": str(fm.get("stale_after")) if fm.get("stale_after") else None,
                          "in_queue": queued, "score": score, "base": base["name"], "base_kind": base["kind"],
                          "base_source": base["source"], "base_commit": base.get("commit"),
                          "why": why + ("; a DRAFT in the steward's queue, not signed" if queued else "")})
    found.sort(key=lambda c: (-c["score"], c["path"]))
    return found


def trust(c: dict) -> str:
    if c["in_queue"]:
        return f"DRAFT IN THE QUEUE, NOT SIGNED (status {c['status']}; drafted by {c['generated_by']}): use it as a draft and say so"
    where = f" in the base {c.get('base')}" if c.get("base") else ""
    if c["signed"]:
        return (f"SIGNED by {', '.join(c['signed_by'])}" + (f" at {c['signed_at']}" if c["signed_at"] else "") + f"{where} ({NO_STEWARD_LIST}); "
                f"status {c['status']}")
    if c.get("accepted_told_by"):
        return (f"ACCEPTED, NOT SIGNED{where}: the steward told the agent to accept it ({c['accepted_told_by']}, as the agent was told; standing "
                f"told the agent): read it as accepted working memory, not as established (status {c['status']})")
    return f"NOT SIGNED{where}: working memory (status {c['status'] or 'not stated'}; written by {c['generated_by'] or 'not stated'})"


def render(found: list) -> str:
    if not found:
        return ("nothing in the knowledge bears on this question by tags, name, title, description or text. That is a result: say so, "
                "raise a note if something should be there, and go on without a page for the boundary of the fresh data: it comes "
                "from the metadata, and the start says why")
    out = [f"{len(found)} page(s) bear on the question. Read each before looking at data.", ""]
    for i, c in enumerate(found, 1):
        out += [f"{i}. {c['path']}  [{c['type']}" + (f", severity {c['severity']}" if c["severity"] else "") + "]",
                f"   {trust(c)}", f"   {c['title']}", f"   bears on the question by {c['why']}",
                f"   from the base {c.get('base')}: {c.get('base_source')}, commit {str(c.get('base_commit') or 'none')[:12]}", f"   file: {c['file']}", ""]
    return "\n".join(out).rstrip()


def cmd_about(a) -> int:
    bundles = list(a.bundle or []) + (bases_of(a.factory) if a.factory else [])
    if not bundles:
        raise Refused("name a wiki (--wiki DIR) or a definition whose knowledge bases are read (--factory DIR)")
    found = about(a.question, list(dict.fromkeys(Path(b).resolve() for b in bundles)), a.drafts or [], a.tag or [], a.limit)
    print(json.dumps(found, indent=1) if a.json else render(found))
    return 0


# ---- the queue of drafts --------------------------------------------------
def overlaps(draft: tuple, bundle_entries: list, generic: set) -> list:
    """The bundle concepts a draft bears on the same subject as, each with why."""
    p, fm, body = draft
    mine, title = subject_of(p, fm, body) - generic, " ".join(sorted(words(fm.get("title"))))
    out = []
    for q, other, other_body in bundle_entries:
        theirs = subject_of(q, other, other_body) - generic
        shared = mine & theirs
        why = None
        if q.stem == p.stem:
            why = "the same file name"
        elif title and title == " ".join(sorted(words(title_of(q, other, other_body)))):
            why = "the same title"
        elif len(shared) >= SHARED_TAGS or (len(shared) >= 2 and len(shared) / max(1, len(mine | theirs)) >= 0.5):
            why = "shared tags: " + ", ".join(sorted(shared))
        if why:
            out.append((q, other, why))
    return out


def draft_problems(draft: tuple, queue: Path, bundles: list, bundle_entries: dict, generic: dict) -> tuple:
    """(problems, the relations the draft declares, the concepts it overlaps)."""
    p, fm, body = draft
    name, problems = p.relative_to(queue).as_posix(), []
    if fm.get("status") != "draft":
        problems.append(f"{name}: status is `{fm.get('status')}`; a page in the queue is at status draft until a steward signs it")
    if any(re.search(r"verif|sign", str(k), re.I) for k in fm) or re.search(r"^Signed-by:", body, re.I | re.M):
        problems.append(f"{name}: it carries a signature (a `verified` event or a `Signed-by` line). No agent signs: only a person adds one, after the merge")
    gen = fm.get("generated")
    if not isinstance(gen, dict) or not str(gen.get("by") or "").strip() or not gen.get("at"):
        problems.append(f"{name}: `generated` says who drafted it and when ({{by: ..., at: ...}})")
    elif str(gen["by"]).startswith("human:"):
        problems.append(f"{name}: `generated.by` names a person; a draft from this loop is generated by the agent that wrote it")
    elif str(gen["by"]).startswith("agent:"):
        problems.append(f"{name}: `generated.by` is `{gen['by']}`, the name you act under in the logs. The knowledge format wants the "
                        "platform and the model there, as `<platform>/<model>` (for example claude-code/<model>), and the format's "
                        f"checker refuses anything else. Write that in `generated.by`, and put your own name in `drafted_from.by: {gen['by']}`: "
                        "it is the same name `resolve --by` takes, so the page and the log name one actor")
    else:
        at = gen.get("at")
        try:
            when = at if isinstance(at, dt.datetime) else dt.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
            when = when if when.tzinfo else when.replace(tzinfo=dt.timezone.utc)
            if when > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10):
                problems.append(f"{name}: `generated.at` ({at}) is later than now. It is read as a clock reading: write the time the "
                                "page was drafted, from the clock, not a round time ahead of it")
        except (ValueError, TypeError):
            problems.append(f"{name}: `generated.at` is a time (2026-01-01T00:00:00Z)")
    sources = fm.get("sources")
    if not isinstance(sources, list) or not sources or not all(isinstance(s, dict) and str(s.get("resource") or "").strip() for s in sources):
        problems.append(f"{name}: it has no sources; every drafted page cites where each thing it says comes from")
    if str(fm.get("type") or "").strip().casefold() == "finding":
        problems.append(f"{name}: it is a finding. A finding comes from a confirming study and a steward's signature, never from a draft")
    src = fm.get("drafted_from")
    if not isinstance(src, dict) or not (src.get("exploration") or src.get("study")) or not (src.get("notes") or src.get("lead")):
        problems.append(f"{name}: `drafted_from` names the exploration or study and the notes or the lead it was drafted from")
    elif src.get("exploration") and "exploring" not in str(fm.get("seen_while") or "") + body.casefold():
        problems.append(f"{name}: it was drafted from an exploration and does not say so; say what was seen while exploring and is not tested")
    if isinstance(src, dict) and (src.get("exploration") or src.get("study")) and not re.search(r"^\*\*Who did what\.\*\*\s+\S", body, re.M):
        problems.append(f"{name}: it does not say who did the work it rests on. Add a paragraph that begins **Who did what.**, from the "
                        "contribution statement of the exploration or study it was drafted from (`explore.py contribution`, `sf.py contribution`), "
                        "with what the log cannot show")
    if isinstance(src, dict) and "by" in src and not re.fullmatch(r"agent:\S+", str(src["by"])):
        problems.append(f"{name}: `drafted_from.by` is `{src['by']}`; it is the drafting agent's own name, agent:<role>-<suffix>, "
                        "the one it acts under in the logs. A person does not draft into this queue")
    # footnotes: what the body cites and what the header lists as sources are the same things
    ids = {str(s.get("id")) for s in sources if isinstance(s, dict) and s.get("id")} if isinstance(sources, list) else set()
    cited = set(re.findall(r"\[\^([^\]]+)\](?!:)", body))
    for missing in sorted(cited - ids):
        problems.append(f"{name}: the body cites [^{missing}], which is not the `id` of any source in the header")
    for unused in sorted(ids - cited):
        problems.append(f"{name}: the source `{unused}` is cited nowhere in the body; every source is there because a statement rests on it")
    declared = fm.get("relates_to") or []
    relations = {}
    if not isinstance(declared, list):
        problems.append(f"{name}: `relates_to` is a list of {{concept, relation, why}}")
        declared = []
    for r in declared:
        if not isinstance(r, dict) or r.get("relation") not in RELATIONS or not str(r.get("why") or "").strip() or not r.get("concept"):
            problems.append(f"{name}: each `relates_to` entry is {{concept: a path in the wiki, relation: one of {', '.join(RELATIONS)}, why: words}}")
            continue
        target = next(((b / str(r["concept"])).resolve() for b in bundles if (b / str(r["concept"])).is_file()), None)
        if target is None:
            problems.append(f"{name}: `relates_to` names {r['concept']}, which is not in the wiki")
            continue
        relations[target] = r
        if r["relation"] == "duplicates":
            problems.append(f"{name}: it says it duplicates {r['concept']}. A duplicate is not queued: link the note to that concept instead")
    over = []
    for b in bundles:
        over += overlaps(draft, bundle_entries[b], generic[b])
    for q, other, why in over:
        if q.resolve() not in relations:
            signed, people = signed_by(other, next((b_ for q_, _, b_ in sum(bundle_entries.values(), []) if q_ == q), ""))
            problems.append(f"{name}: it bears on the same subject as {shown(next(b for b in bundles if q.resolve().is_relative_to(b.resolve())), q)} "
                            f"({'signed by ' + ', '.join(people) if signed else 'not signed'}; {why}) and does "
                            "not say how it relates to it. Add a `relates_to` entry: extends, narrows, corrects, contradicts or beside")
    return problems, relations, over


def pinned_checkers(pins: Path = CHECKERS) -> dict:
    """The checksums of the checkers this factory will run, each with the name it is listed under."""
    try:
        listed = (yaml.safe_load(pins.read_text(encoding="utf-8")) or {}).get("checkers") or []
    except (OSError, yaml.YAMLError, AttributeError):
        return {}
    return {str(c["sha256"]).lower(): str(c.get("name") or "") for c in listed if isinstance(c, dict) and re.fullmatch(r"[0-9a-fA-F]{64}", str(c.get("sha256") or ""))}


def run_checker(checker: Path, queue: Path, pins: Path = CHECKERS) -> tuple:
    """(exit code, what it printed, what it wrote to standard error, its checksum). The file is read once; the bytes
    that were read are the bytes whose checksum is looked up and the bytes that run, from a private copy, so the file
    cannot be exchanged between the look-up and the run. A file whose checksum is not pinned is not run."""
    try:
        code_bytes = Path(checker).read_bytes()
    except OSError:
        raise Refused(f"the format's checker is not at {checker} (name the file of the checker your knowledge format has; factory/checkers.yaml lists the ones this factory will run)")
    sha = hashlib.sha256(code_bytes).hexdigest()
    pinned = pinned_checkers(pins)
    if sha not in pinned:
        raise Refused(f"`{checker}` is not a checker this factory runs: its checksum ({sha[:12]}...) is not pinned in "
                      f"factory/checkers.yaml, so it is not run. check-drafts runs a checker only when its bytes are listed there "
                      f"({', '.join(sorted(set(pinned.values()))) or 'none is listed'}); a new checker is pinned by a reviewed change "
                      "to that file, never named on the command line by whoever wants the queue to pass")
    private = Path(tempfile.mkdtemp(prefix="sf-checker-"))
    try:
        copy = private / (pinned[sha] or "checker.py")
        copy.write_bytes(code_bytes)
        run = subprocess.run([sys.executable, "-I", str(copy), str(queue)], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             cwd=private)
    finally:
        shutil.rmtree(private, ignore_errors=True)
    return run.returncode, run.stdout, run.stderr, sha


def source_problems(name: str, p: Path, queue: Path, bundles: list, sources) -> list:
    """A source that is a path names a file that exists: read from the folders above the queue (a path from the top
    of the repository), from the draft's own folder, or from the folder the page would have in the wiki."""
    out = []
    rel_dir = p.parent.relative_to(queue)
    for s_ in sources if isinstance(sources, list) else []:
        res = str(s_.get("resource") or "").strip() if isinstance(s_, dict) else ""
        if not res:
            continue
        if ADDRESS.match(res):  # an address: one of the two kinds this tool can tell from a path, and well formed
            if not (HTTPS.fullmatch(res) or DOI.fullmatch(res)):
                out.append(f"{name}: the source `{res}` is neither a path nor an address this tool knows: an address is "
                           "`https://` with a host name, or `doi:10.<registrant>/<name>`. Whether an address answers is not checked")
            continue
        path = res.split("#", 1)[0]
        # a path names a file, and stays inside the folder it is read from: the draft's own folder, a folder above the
        # queue (a path from the top of the repository), or the wiki the page would join
        above = [] if ".." in Path(path).parts else [(b, b) for b in list(queue.parents)[:8]]  # from a folder above the queue, no climbing
        bases = [(p.parent, queue), *above, (queue, queue)] + [(b / rel_dir, b) for b in bundles]
        found = False
        for base, top in bases:
            target = (base / path).resolve()
            if not Path(path).is_absolute() and target.is_file() and target.is_relative_to(top.resolve()):
                found = True
        if not found:
            out.append(f"{name}: the source `{res}` is a path and no file is there (read from the folders above the queue, the "
                       "draft's own folder and its place in the wiki; a folder is not a file, and a path that climbs out of those "
                       "places is not read). A source exists: give the path of the receipt, or an address")
    return out


def check_drafts(queue: Path, bundles: list, checker: Path | None = None, pins: Path = CHECKERS) -> tuple:
    """(problems, the queue as a mapping). Nothing is written when there is a problem."""
    queue, bundles = Path(queue).resolve(), [Path(b).resolve() for b in bundles]
    if not queue.is_dir():
        raise Refused(f"the queue {queue} is not a directory")
    problems, report, checker_sha = [], [], None
    if checker is not None:
        code, printed, complained, checker_sha = run_checker(Path(checker), queue, pins)
        report = printed.strip().splitlines()
        if code != 0:
            problems += ["the format's checker: " + ln for ln in report if re.match(r"^[EF]\d", ln)] or [
                "the format's checker failed: " + (complained.strip() or printed.strip())[-300:]]
    for p in sorted(queue.rglob("*.md")):
        if p.name not in NOT_CONCEPTS and front_matter(p)[0] is None:
            problems.append(f"{p.relative_to(queue).as_posix()}: no front matter that parses; a drafted page carries the queue's header")
    drafts = [d for d in concepts(queue) if d[1]]
    bundle_entries = {b: concepts(b) for b in bundles}
    generic = {}
    for b, entries in bundle_entries.items():
        counts = {}
        for q_, fm, b_ in entries:
            for t in subject_of(q_, fm, b_):
                counts[t] = counts.get(t, 0) + 1
        generic[b] = {t for t, n in counts.items() if n > max(2, GENERIC_SHARE * len(entries))}  # in a small wiki nothing is generic
    listing, seen = [], {}
    for d in drafts:
        probs, relations, _ = draft_problems(d, queue, bundles, bundle_entries, generic)
        problems += probs
        p, fm, _ = d
        problems += source_problems(p.relative_to(queue).as_posix(), p, queue, bundles, fm.get("sources"))
        key = " ".join(sorted(words(fm.get("title"))))
        if key in seen or p.stem in {q.stem for q in seen.values()}:
            problems.append(f"{p.relative_to(queue).as_posix()}: the queue already holds a draft with this title or name")
        seen[key] = p
        listing.append({"path": p.relative_to(queue).as_posix(), "sha256": sha_file(p), "type": fm.get("type"), "title": fm.get("title"),
                        "status": fm.get("status"), "signed": False, "generated_by": (fm.get("generated") or {}).get("by") if isinstance(fm.get("generated"), dict) else None,
                        "drafted_from": fm.get("drafted_from"),
                        **({"drafted_by": fm["drafted_from"]["by"]} if isinstance(fm.get("drafted_from"), dict) and fm["drafted_from"].get("by") else {}),
                        "relates_to": [{"concept": r["concept"], "relation": r["relation"], "why": r["why"]} for r in relations.values()],
                        "contradicts_a_concept": any(r["relation"] == "contradicts" for r in relations.values())})
    listing.sort(key=lambda d: (not d["contradicts_a_concept"], d["path"]))
    return problems, {"for": "the steward", "drafts": listing, "signed": 0, "checker": ({"file": Path(checker).name, "sha256": checker_sha, "last_line": report[-1] if report else ""}
                                                                            if checker is not None else None),
                      "says": "every page here is a draft. None is signed, and no agent signs: a steward reads each, merges it "
                              "into the wiki by pull request, and signs it"}


def write_queue(queue: Path, q: dict) -> None:
    (queue / "queue.json").write_text(json.dumps(q, indent=1) + "\n")
    lines = ['---', 'okf_version: "0.2"', '---', '', '# Drafts waiting for the steward', '',
             q["says"][0].upper() + q["says"][1:] + ".", ""]
    for d in q["drafts"]:
        rel = "; ".join(f"{r['relation']} {r['concept']}" for r in d["relates_to"])
        lines.append(f"- [{d['title']}]({d['path']}), status: draft, not signed" + (f" ({rel})" if rel else "")
                     + (" **contradicts a page in the wiki: steward review first**" if d["contradicts_a_concept"] else ""))
    (queue / "index.md").write_text("\n".join(lines) + "\n")


def cmd_check_drafts(a) -> int:
    problems, q = check_drafts(Path(a.queue), [Path(b) for b in a.bundle], Path(a.checker) if a.checker else None)
    for p in problems:
        print("check-drafts:", p)
    if problems:
        raise Refused(f"{len(problems)} problem(s): the queue is not ready for the steward, and its index is not written")
    write_queue(Path(a.queue).resolve(), q)
    print(f"check-drafts: PASS. {len(q['drafts'])} draft(s) in the queue for the steward, none signed"
          + (f", {sum(d['contradicts_a_concept'] for d in q['drafts'])} of them say they contradict a page in the wiki"
             if any(d["contradicts_a_concept"] for d in q["drafts"]) else "")
          + (f". The format's checker: {q['checker']['last_line']}" if q["checker"] else ". The format's checker was not run (no --checker)"))
    return 0


# ---- a steward's acceptance of drafts into the wiki: a request an agent writes, a pull request the steward merges ----
ACCEPT = "acceptance"
ACCEPT_FOLDER = "acceptance-request"
ACCEPT_LOG = "acceptances.jsonl"  # beside the queue: each request, each acceptance recorded, each verification asked
PRACTICE, PULL_REQUEST = "practice", "pull-request"
MERGE_FOUND, VERIFIED = "merge found, people not verified", "verified"


def study_tool():
    """tools/sf.py beside this file, as refuse_inside_a_look loaded it: the one reading of a merge, a platform record and a verification."""
    if "sf" not in sys.modules:
        refuse_inside_a_look()
    return sys.modules["sf"]


def _sf(fn, *args, **kw):
    """Call the study tool, its refusals as this tool's."""
    sf = study_tool()
    try:
        return fn(*args, **kw)
    except sf.Refused as r:
        raise Refused(str(r))


class Queue:
    """A queue of drafts as the study tool's merge and verification read a folder: `.d`, and the log beside it."""
    def __init__(self, d):
        self.d = Path(d).resolve()

    def events(self) -> list:
        return common.json_lines(self.d / ACCEPT_LOG, keep_unreadable=False)

    def add(self, kind: str, data: dict) -> dict:
        ev = self.events()
        body = {"seq": len(ev), "at": common.now(), "kind": kind, "data": data, "prev": ev[-1]["hash"] if ev else "genesis"}
        body["hash"] = common.sha_text(json.dumps(body, sort_keys=True))
        with (self.d / ACCEPT_LOG).open("a") as f:
            f.write(json.dumps(body, sort_keys=True) + "\n")
        return body


def rel_to_repo(p: Path) -> str:
    sf = study_tool()
    repo = sf.repo_of(Queue(p))
    p = Path(p).resolve()
    return p.relative_to(repo).as_posix() if repo is not None and p.is_relative_to(repo) else p.name


def acceptance_manifest(queue: Path, wiki: Path, pages: list) -> dict:
    """What an acceptance binds: each draft by checksum, where it goes in the wiki, and that nothing is there now."""
    out = []
    for name in pages:
        draft = (queue / name).resolve()
        if not draft.is_file() or not draft.is_relative_to(queue.resolve()) or draft.suffix != ".md":
            raise Refused(f"`{name}` is no page in the queue {queue.name}")
        fm, body = front_matter(draft)
        if str((fm or {}).get("status")) != "draft":
            raise Refused(f"`{name}` is not at status draft")
        to = wiki.resolve() / draft.relative_to(queue.resolve())
        out.append({"draft": draft.relative_to(queue.resolve()).as_posix(), "sha": sha_file(draft), "title": title_of(draft, fm or {}, body),
                    "to": rel_to_repo(to), "there_now": sha_file(to)})
    return {"schema": "science-factory/acceptance-request/v1", "act": ACCEPT, "queue": rel_to_repo(queue), "wiki": rel_to_repo(wiki), "pages": out}


def acceptance_top(m: dict, recommend: str, why: str, asked: list, queue: Path) -> list:
    titles = "; ".join(p["title"] for p in m["pages"][:3]) + (f"; and {len(m['pages']) - 3} more" if len(m["pages"]) > 3 else "")
    sources = []
    for p in m["pages"]:
        fm, _ = front_matter(queue / p["draft"])
        sources += [str(x) for x in (fm or {}).get("sources") or []][:3]
    return common.layered_summary(
        title=f"Knowledge acceptance: {len(m['pages'])} page(s) into the wiki", recommend=recommend, why=why,
        deciding=f"Whether, as the steward, to accept into the wiki, signed by you: {titles}. Agents read signed pages as established.",
        leads_to={"merge": ("The pages enter the wiki, signed by you." if study_tool().one_scientist(Queue(queue)) else
                            "The pages enter the wiki, signed by you once GitHub confirms who approved."),
                  "change": "Nothing enters; the agent revises the drafts and asks again.",
                  "close": "Nothing enters; the drafts stay in the queue, unsigned."},
        wrong="A wrong page signed is read as established by later work until corrected. A sound one held back goes unread.",
        asked=asked, verdict="The queue's rules passed (check-drafts): each page is at status draft, has sources and says what it was drafted from.",
        tried="Each page was drafted from notes and leads of the work named in its front matter.",
        depends_on="Its sources: " + ("; ".join(sources[:5]) or "none listed") + ".",
        record=[(f"The draft {p['draft']}", f"../{p['draft']}") for p in m["pages"]] + [("What merging binds, by checksum", "manifest.json")])


def cmd_request_acceptance(a) -> int:
    sf = study_tool()
    queue, wiki = Path(a.queue).resolve(), Path(a.wiki).resolve()
    _sf(sf.Study.check_actor, a.by)
    if str(a.by).startswith("agent:") and not a.model:
        raise Refused(sf.NO_MODEL)
    recommend, why, asked = _sf(sf.recommendation_of, a)
    problems, _q = check_drafts(queue, [wiki])
    if problems:
        raise Refused("the queue does not pass check-drafts: " + "; ".join(problems[:4]) + ". Nothing was written")
    m = acceptance_manifest(queue, wiki, a.page)
    placed = [p["to"] for p in m["pages"] if p["there_now"]]
    if placed:
        raise Refused("the wiki already holds " + ", ".join(placed) + ": an acceptance adds a page, never writes over one")
    rules = acceptance_rules(a)
    if rules.get("route") != PULL_REQUEST:
        raise Refused(f"this factory takes the acceptance as {rules.get('route')}, not as a pull request: the agent records the steward's word "
                      "with `knowledge.py told-the-agent`. A group that wants the pull request says `route: pull-request` under "
                      "`procedure.knowledge_acceptance` in factory.yaml")
    m.update(prepared={"by": a.by, "model": a.model, "at": common.now()}, protected_branch=rules.get("protected_branch"),
             repository=rules.get("repository"), recommendation={"recommend": recommend, "why": why},
             asked=[{"question": q, "answer": x} for q, x in asked])
    details = ["This is a request to accept drafted pages into the wiki. Nothing enters it by this file: the acceptance is the steward's "
               "act, approving and merging the pull request that carries this folder on the protected branch. The job that follows the "
               "merge moves each page into the wiki, and the platform's answer about who approved signs it.", ""]
    for p in m["pages"]:
        details += [f"## {p['title']}", "", f"From `{p['draft']}` to `{p['to']}`.", "", "```markdown", *(queue / p["draft"]).read_text().rstrip().splitlines(), "```", ""]
    msha, ssha = _sf(sf.write_request, Queue(queue), ACCEPT_FOLDER, _sf(sf.readable_top, acceptance_top(m, recommend, why, asked, queue)) + details, m)
    Queue(queue).add("acceptance.requested", {"manifest_sha": msha, "summary_sha": ssha, "pages": [p["draft"] for p in m["pages"]], "by": a.by})
    print(f"acceptance request written: {rel_to_repo(queue)}/{ACCEPT_FOLDER}/EVIDENCE.md and manifest.json (manifest sha256 {msha[:16]}). Nothing "
          "enters the wiki: the steward's approval and merge of the pull request that carries it is the acceptance")
    for line in common.agent_route(rel_to_repo(queue), f"Knowledge acceptance: {len(m['pages'])} page(s)", f"agent/acceptance-{queue.name}",
                                   f"{rel_to_repo(queue)}/{ACCEPT_FOLDER}/EVIDENCE.md", m.get("protected_branch")):
        print(line)
    return 0


def acceptance_problems(queue: Path, wiki: Path, merged: dict | None = None) -> list:
    if merged is None:
        try:
            asked = json.loads((queue / ACCEPT_FOLDER / "manifest.json").read_text())
            text = (queue / ACCEPT_FOLDER / "EVIDENCE.md").read_text()
        except (OSError, ValueError):
            return [f"the queue holds no readable {ACCEPT_FOLDER}/manifest.json and EVIDENCE.md: run `knowledge.py request-acceptance`"]
        if asked.get("evidence_summary_sha") != common.sha_text(text):
            return ["the evidence summary (EVIDENCE.md) is not the one the manifest names: it was edited after the request was written"]
    else:
        asked = merged
    try:
        here = acceptance_manifest(queue, wiki, [p["draft"] for p in asked.get("pages") or []])
    except Refused as r:
        return [str(r)]
    return [f"{p['draft']}: " + ("changed since the request" if p["sha"] != q["sha"] else "the wiki holds a page there now")
            for p, q in zip(asked.get("pages") or [], here["pages"]) if p["sha"] != q["sha"] or q["there_now"]] + (
        ["the request names another queue or wiki"] if (asked.get("queue"), asked.get("wiki")) != (here["queue"], here["wiki"]) else [])


def cmd_check_request(a) -> int:
    problems = acceptance_problems(Path(a.queue).resolve(), Path(a.wiki).resolve())
    if problems:
        raise Refused("the acceptance request does not match the files as they stand: " + "; ".join(problems[:6])
                      + ". Write it again (`knowledge.py request-acceptance`), and have it approved as it then stands")
    print("acceptance request: the manifest matches the files as they stand")
    return 0


def add_verified(page: Path, event: dict) -> None:
    """Write `event` into the page's `verified` list, and its status from draft to accepted."""
    fm, body = front_matter(page)
    fm = dict(fm or {})
    fm["status"] = "accepted"
    fm["verified"] = events_of(fm) + [event]
    page.write_text("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True) + "---\n" + body.lstrip("\n"))


def cmd_accept(a) -> int:
    """The steward's acceptance: from the merge of the request (`--record-merge`, by the job that follows it, under the platform's
    name), or typed for practice (`--local-practice`). Each page moves from the queue into the wiki with a `verified` event."""
    sf = study_tool()
    queue, wiki = Path(a.queue).resolve(), Path(a.wiki).resolve()
    q = Queue(queue)
    if a.record_merge:
        if not sf.PLATFORM_ACTOR.fullmatch(str(a.by)):
            raise Refused("a merged acceptance is recorded under the platform's name (`--by platform:github`), by the job that follows the merge")
        rules = acceptance_rules(a)
        if rules.get("route") != PULL_REQUEST:
            raise Refused(f"this factory's acceptance is not a pull request (its route is {rules.get('route')}): nothing merged is recorded as one")
        rec = _sf(sf.platform_record, a.platform_record, ACCEPT, {ACCEPT: rules})
        if rec["merge_commit"] != a.record_merge or rec["branch"] != rules.get("protected_branch"):
            raise Refused("the platform's record is not of a merge of this commit into the protected branch")
        problems, found = sf.merge_problems(q, {"commit": rec["merge_commit"], "branch": rec["branch"]}, ACCEPT_FOLDER,
                                            [str(x) for x in rules.get("merge_methods") or ["merge"]])
        if problems:
            raise Refused("the merge does not check out, so nothing is accepted: " + "; ".join(problems))
        manifest = found["manifest"]
        wrong = acceptance_problems(queue, wiki) or acceptance_problems(queue, wiki, merged=manifest)
        if wrong:
            raise Refused("the drafts here are not the ones the merged request binds: " + "; ".join(wrong[:6]))
        merge = {"commit": rec["merge_commit"], "branch": rec["branch"], "pull_request": rec["pull_request"], "url": rec["url"],
                 "platform": rec["platform"], "people": rec["people"], "manifest_sha": found["sha"], "method": found["method"],
                 "parents": found["parents"], "approvals_asked": int(rules.get("approvals") or 1),
                 "repository": manifest.get("repository") or rules.get("repository")}
        event = {"by": a.by, "at": common.now(), "route": PULL_REQUEST, "merge_commit": rec["merge_commit"], "pull_request": rec["url"],
                 "approved_as_handed": rec["people"]["approved"], "standing": MERGE_FOUND}
        route = PULL_REQUEST
    else:
        _sf(sf.need_person, a, "accepting a page into the wiki")
        if not a.local_practice:
            raise Refused("in a real repository the acceptance is a pull request: `knowledge.py request-acceptance` writes it, the steward "
                          "approves and merges it, and the job that follows the merge records it. Typed, it is practice: `--local-practice`")
        manifest = acceptance_manifest(queue, wiki, a.page or [])
        merge, route = None, PRACTICE
        event = {"by": a.by, "at": common.now(), "route": PRACTICE, "evidence": a.evidence, "standing": PRACTICE}
    move_into_wiki(queue, wiki, manifest, event)
    e = q.add("acceptance.recorded", {"route": route, "merge": merge, "pages": [{"draft": p["draft"], "to": p["to"]} for p in manifest["pages"]],
                                      "by": a.by})
    print(f"accepted into {rel_to_repo(wiki)}: " + ", ".join(p["to"] for p in manifest["pages"]) + f" ({route}"
          + (f"; standing `{MERGE_FOUND}` until `knowledge.py verify-acceptance` asks the platform)" if merge else "; typed at a command line)")
          + f". Log {e['seq']}:{e['hash'][:16]}")
    return 0


def acceptance_rules(a) -> dict:
    sf = study_tool()
    return _sf(sf.act_rules, Path(getattr(a, "factory", None) or sf.FACTORY), ACCEPT)


def move_into_wiki(queue: Path, wiki: Path, manifest: dict, event: dict) -> None:
    for p in manifest["pages"]:
        src, dest = queue / p["draft"], wiki / Path(p["draft"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        add_verified(dest, event)
        src.unlink()


def cmd_told_the_agent(a) -> int:
    """The steward's acceptance told to the agent in plain words: the agent records it in their words, with the name it was given,
    and moves each page from the queue into the wiki at status accepted, with an event standing `told the agent`. Such a page is
    accepted and not signed: only a person's verified approval signs a page, and nothing that opens data or signs a finding reads
    an accepted page as signed."""
    sf = study_tool()
    queue, wiki = Path(a.queue).resolve(), Path(a.wiki).resolve()
    if not str(a.by).startswith("agent:") or str(a.by).lower() in sf.PLACEHOLDER_ACTORS:
        raise Refused("an acceptance told to the agent is recorded by that agent, under agent:<its name>; typed by a person it is "
                      "`accept --local-practice`")
    if not a.model:
        raise Refused(sf.NO_MODEL)
    rules = acceptance_rules(a)
    if rules.get("route") != sf.TOLD_ROUTE:
        raise Refused(f"this factory takes the acceptance as {rules.get('route') or 'nothing it names'}, not as the steward's word to the agent"
                      + (": write the request with `request-acceptance` for the steward to approve" if rules.get("route") == PULL_REQUEST else ""))
    told_by = " ".join(str(a.told_by or "").split())
    if not told_by or re.match(r"(?i)(human|agent|platform):", told_by):
        raise Refused("`--told-by` is the steward's name or login in words, as they gave it: it is shown as given and checked by nothing, so "
                      "it is no actor's id")
    in_words = " ".join(str(a.in_words or "").split())
    if len(in_words.split()) < 3:
        raise Refused("`--in-words` is what the steward said, in their own words, as they said it")
    problems, _q = check_drafts(queue, [wiki])
    if problems:
        raise Refused("the queue does not pass check-drafts: " + "; ".join(problems[:4]) + ". Nothing entered the wiki")
    manifest = acceptance_manifest(queue, wiki, a.page)
    placed = [p["to"] for p in manifest["pages"] if p["there_now"]]
    if placed:
        raise Refused("the wiki already holds " + ", ".join(placed) + ": an acceptance adds a page, never writes over one")
    event = {"by": a.by, "model": a.model, "at": common.now(), "route": sf.TOLD_ROUTE, "told_by": told_by, "in_words": in_words, "standing": sf.TOLD}
    move_into_wiki(queue, wiki, manifest, event)
    e = Queue(queue).add("acceptance.recorded", {"route": sf.TOLD_ROUTE, "merge": None, "told_by": told_by, "in_words": in_words,
                                                 "pages": [{"draft": p["draft"], "to": p["to"]} for p in manifest["pages"]], "by": a.by, "model": a.model})
    print(f"accepted into {rel_to_repo(wiki)}: " + ", ".join(p["to"] for p in manifest["pages"]) + f" (told the agent by {told_by}; standing "
          f"`{sf.TOLD}`: accepted, not signed). Log {e['seq']}:{e['hash'][:16]}")
    return 0


def cmd_verify_acceptance(a) -> int:
    """Ask the platform about the last acceptance recorded from a merge; on its `verified`, each page is signed by the accounts it
    names as approving, with the platform as the source. Only that answer signs a page accepted by pull request."""
    sf = study_tool()
    queue, wiki = Path(a.queue).resolve(), Path(a.wiki).resolve()
    q = Queue(queue)
    e = next((x for x in reversed(q.events()) if x["kind"] == "acceptance.recorded" and x["data"].get("route") == PULL_REQUEST), None)
    if e is None:
        raise Refused("no acceptance recorded from a merge in this queue's log")
    said = _sf(sf.verify_act, q, [], e, ACCEPT, Path(getattr(a, "factory", None) or sf.FACTORY))
    people = [p["login"] for p in (said.get("told") or {}).get("approved_by") or []]
    good = said.get("result") == VERIFIED and not (said.get("stand_in_for_the_platform") and not sf.STAND_INS_COUNT)
    if not a.report_only:
        q.add("acceptance.verification", {"of": {"seq": e["seq"], "hash": e["hash"]}, "result": said.get("result"), "problems": said.get("problems"),
                                          "approved_by": people, "stand_in_for_the_platform": said.get("stand_in_for_the_platform")})
        if good:
            for p in e["data"]["pages"]:
                page = wiki / p["draft"]
                if page.is_file():
                    for login in people:
                        add_verified(page, {"by": f"human:{login}", "at": common.now(), "route": PULL_REQUEST, "via": "platform:github",
                                            "merge_commit": e["data"]["merge"]["commit"], "standing": VERIFIED})
    print(json.dumps({"acceptance": e["data"]["pages"], "standing": VERIFIED if good else MERGE_FOUND, "result": said.get("result"),
                      "problems": said.get("problems"), "approved_by": people, "recorded": not a.report_only}, indent=1))
    if not good:
        raise Refused("not verified: " + " | ".join((said.get("problems") or [])[:3]))
    return 0


# ---- the self-test --------------------------------------------------------
def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/knowledge.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    """Every command and every option, spelled out; no option is taken by its first letters."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("about", allow_abbrev=False)
    p.add_argument("--question", required=True)
    p.add_argument("--wiki", "--bundle", dest="bundle", action="append", default=None, type=Path,
                   help="a wiki: a directory of Markdown pages (any directory of pages in the Open Knowledge Format is one); repeatable")
    p.add_argument("--factory", default=None, type=Path,
                   help="a definition: every knowledge base it declares (this repository's own and each referenced one), with --wiki or without")
    p.add_argument("--drafts", action="append", default=None, type=Path, help="a queue of drafted pages; repeatable")
    p.add_argument("--tag", action="append", default=None, help="a tag to search by as well; repeatable")
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_about)
    p = sub.add_parser("check-drafts", allow_abbrev=False)
    p.add_argument("--queue", required=True)
    p.add_argument("--wiki", "--bundle", dest="bundle", action="append", required=True, help="the wiki the drafts would join; repeatable")
    p.add_argument("--checker", default=None, help="the checker of the knowledge format, a program of yours or of whoever keeps the format; run only when its checksum is pinned in factory/checkers.yaml")
    p.set_defaults(fn=cmd_check_drafts)
    def acts(p, by_required=True):
        p.add_argument("--queue", required=True, help="the queue of drafts")
        p.add_argument("--wiki", required=True, help="the wiki the pages join")
        p.add_argument("--by", required=by_required, default=None, help="who acts: agent:<id>, human:<id> (practice) or platform:<host>")
        p.add_argument("--model", default=None, help="the model that acts, when an agent does")
        p.add_argument("--factory", default=None, help="the definition whose acceptance this follows (default: factory/ beside the tools); "
                                                       "its code must be this package's own")
    p = sub.add_parser("told-the-agent", allow_abbrev=False,
                       description="the steward's acceptance told to the agent: the agent moves the pages into the wiki, accepted and not signed")
    acts(p)
    p.add_argument("--page", action="append", required=True, help="a draft in the queue, by its path there; repeatable")
    p.add_argument("--told-by", dest="told_by", required=True, help="the steward's name or login in words, as they gave it; checked by nothing")
    p.add_argument("--in-words", dest="in_words", required=True, help="what the steward said, in their own words")
    p.set_defaults(fn=cmd_told_the_agent)
    p = sub.add_parser("request-acceptance", allow_abbrev=False,
                       description="an agent writes the request to accept drafts into the wiki; nothing enters it until the steward merges")
    acts(p)
    p.add_argument("--page", action="append", required=True, help="a draft in the queue, by its path there; repeatable")
    p.add_argument("--recommend", required=True, help="the agent's recommendation: merge, change or close")
    p.add_argument("--why", required=True, help="why, in a sentence or two")
    p.add_argument("--asked", action="append", default=None, metavar="QUESTION=ANSWER", help="a question asked of the steward and their answer")
    p.set_defaults(fn=cmd_request_acceptance)
    p = sub.add_parser("check-request", allow_abbrev=False, description="does the acceptance request still match the drafts? the required check")
    acts(p, by_required=False)
    p.set_defaults(fn=cmd_check_request)
    p = sub.add_parser("accept", allow_abbrev=False, description="the steward's acceptance: the merge of the request (--record-merge), or typed for practice")
    acts(p)
    p.add_argument("--page", action="append", default=None, help="with --local-practice: a draft to accept; repeatable")
    p.add_argument("--evidence", default=None, help="with --local-practice: an https link")
    p.add_argument("--local-practice", dest="local_practice", action="store_true")
    p.add_argument("--record-merge", dest="record_merge", default=None, metavar="COMMIT")
    p.add_argument("--platform-record", dest="platform_record", default=None)
    p.set_defaults(fn=cmd_accept)
    p = sub.add_parser("verify-acceptance", allow_abbrev=False, description="ask the platform who approved the last acceptance, and sign the pages on its answer")
    acts(p, by_required=False)
    p.add_argument("--report-only", dest="report_only", action="store_true")
    p.set_defaults(fn=cmd_verify_acceptance)
    p = sub.add_parser("selftest", allow_abbrev=False)
    p.add_argument("--checker", default=None)
    return ap


def refuse_inside_a_look() -> None:
    """A look runs a script on working data and calls no tool of this package; the study tool, beside this file,
    holds the one reading of whether a process was started from inside a look."""
    spec = _source_spec("sf", HERE / "sf.py")
    sf = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("sf", sf)
    spec.loader.exec_module(sf)
    why = common.inside_a_look(sf.fence, ". A script the tools run works on data; it does not call the tools of this package")
    if why:
        raise Refused(why)
    sf.refuse_dirty_environment()  # the same clean start as the study tool: a PYTHON variable that adds code is refused here too


def main() -> int:
    ap = build_parser()
    a = ap.parse_args()
    try:
        refuse_inside_a_look()
        if a.cmd == "selftest":
            return selftest(Path(a.checker) if a.checker else None)
        if getattr(a, "factory", None) and isinstance(a.factory, str):
            _sf(study_tool().refuse_foreign_definition, a.factory, False, "knowledge.py")
        return a.fn(a)
    except Refused as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as e:
        print(f"REFUSED: a file could not be read ({type(e).__name__}: {e})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
