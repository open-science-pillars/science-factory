# The self-test of tools/knowledge.py, moved out of it unchanged. Not a tool and not a module of its own: `knowledge.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in knowledge.py's own globals, so every name here is the tool's, as it was when this stood in the file.

def selftest(checker: Path | None) -> int:
    results = []

    def ok(name: str, cond) -> None:
        results.append((name, bool(cond)))

    if checker is not None and not Path(checker).is_file():
        print(f"selftest: FAIL (the format's checker is not at {checker})")
        return 1
    tmp = Path(tempfile.mkdtemp(prefix="knowledge-selftest-")).resolve()
    try:
        bundle = tmp / "hydro" / "knowledge"
        for sub in ("gotchas", "recipes", "datasets"):
            (bundle / sub).mkdir(parents=True)
        (bundle / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# toy\n')

        def concept(rel: str, title: str, tags: str, extra: str = "", body: str = "Body.") -> Path:
            p = bundle / rel
            p.write_text(f"---\ntype: {'recipe' if rel.startswith('recipes') else 'dataset' if rel.startswith('datasets') else 'dataset-gotcha'}\n"
                         f"spheres: [hydrosphere]\ntitle: \"{title}\"\ndescription: \"{title}\"\ntags: [{tags}]\n"
                         f"generated: {{ by: claude-code/test, at: 2026-01-01T00:00:00Z }}\n{extra}status: stable\n---\n\n# {title}\n\n{body}\n")
            return p

        signed = "verified: { by: human:toy-responsible-scientist, at: 2026-01-02T00:00:00Z }\n"
        concept("recipes/river-gauge-confrontation.md", "Confronting a satellite river elevation with a gauge", "swot, confrontation, gauge, stage, hydrology",
                signed, "See `knowledge/datasets/reach-product.md` and the datum gotcha.")
        concept("datasets/reach-product.md", "The reach product", "riversp, product, hydrology", signed)
        concept("gotchas/datum.md", "A satellite elevation and a gauge are on different datums", "swot, datum, gauge, elevation, hydrology",
                "dataset: ../datasets/reach-product.md\n")
        concept("gotchas/soil.md", "Soil moisture radar loss", "smap, radar, hydrology", signed)
        concept("gotchas/machine.md", "River gauge stage is provisional", "gauge, provisional, stage, hydrology", "verified: { by: process:ci, at: 2026-01-02T00:00:00Z }\n")

        found = about("How well does SWOT river height follow the gauge?", [bundle])
        paths = [c["path"] for c in found]
        ok("about finds the concepts that bear on the question", "hydro/knowledge/recipes/river-gauge-confrontation.md" in paths and "hydro/knowledge/gotchas/datum.md" in paths)
        ok("about leaves out what does not bear on it", "hydro/knowledge/gotchas/soil.md" not in paths)
        ok("about follows a link to a concept the words did not find", any(c["path"].endswith("datasets/reach-product.md") and "linked from" in c["why"] for c in found))
        by = {c["path"].rsplit("/", 1)[1]: c for c in found}
        ok("about says who signed a signed concept", by["river-gauge-confrontation.md"]["signed"] and by["river-gauge-confrontation.md"]["signed_by"] == ["human:toy-responsible-scientist"])
        ok("about says a concept nobody signed is not signed", not by["datum.md"]["signed"] and "NOT SIGNED" in trust(by["datum.md"]))
        ok("a machine's `verified` event is not a sign-off", not by["machine.md"]["signed"])
        ok("about puts the best match first", found[0]["path"].endswith("river-gauge-confrontation.md"))
        ok("about says so when nothing bears on the question", "nothing in the knowledge bears" in render(about("Does the ocean close its heat budget?", [bundle])))
        ok("about refuses a question with no words", _refuses(about, "is it?", [bundle]))

        queue = tmp / "queue"
        (queue / "gotchas").mkdir(parents=True)
        base = {"type": "dataset-gotcha", "spheres": ["hydrosphere"], "title": "Passes flagged degraded sit at low stage",
                "description": "what was seen while exploring one year at one reach", "tags": ["reach_q", "low-stage", "quality"],
                "generated": {"by": "claude-code/test", "at": "2026-11-25T00:00:00Z"}, "status": "draft", "seen_while": "exploring",
                "drafted_from": {"exploration": "EXPLORATION-0001", "notes": ["NOTE-001"]},
                "sources": [{"id": "analysis", "resource": "https://example.invalid/exploration/output-records/A-003.json", "title": "the analysis"}]}

        who = "**Who did what.** Explored by agent:analyst-0101 (an AI agent, model test as declared); reviewed by agent:review-0101. The log cannot show thinking that left no event."

        def draft(name: str = "gotchas/degraded-at-low-stage.md", body: str = "Seen while exploring.[^analysis]\n\n" + who + "\n\n[^analysis]: the analysis", **change) -> Path:
            fm = {k: v for k, v in {**base, **change}.items() if v is not None}
            p = queue / name
            p.write_text("---\n" + yaml.safe_dump(fm, sort_keys=False) + "---\n\n# " + str(fm.get("title")) + "\n\n" + body + "\n")
            return p

        def problems() -> list:
            return check_drafts(queue, [bundle], checker)[0]

        d = draft()
        ok("a complete draft passes" + (", and the format's checker ran on it" if checker else ""), problems() == [])
        q = check_drafts(queue, [bundle], checker)[1]
        ok("the queue lists the draft as not signed", q["drafts"][0]["signed"] is False and q["signed"] == 0 and (checker is None or "conformant" in q["checker"]["last_line"]))
        draft(status="stable")
        ok("a draft marked stable is refused", any("status is `stable`" in p for p in problems()))
        draft(verified={"by": "human:someone", "at": "2026-11-25T00:00:00Z"})
        ok("a draft marked as signed by a person is refused", any("`verified` event" in p for p in problems()))
        draft(verified={"by": "process:ci", "at": "2026-11-25T00:00:00Z"})
        ok("a draft with any `verified` event is refused", any("`verified` event" in p for p in problems()))
        draft(sources=None)
        ok("a draft without sources is refused", any("no sources" in p for p in problems()))
        draft(sources=[{"id": "analysis", "title": "no resource"}])
        ok("a draft whose source names no resource is refused, by this tool and by the format's checker",
           any("no sources" in p for p in problems()) and (checker is None or any("format's checker: E7" in p for p in problems())))
        draft(drafted_from=None)
        ok("a draft that does not say what it was drafted from is refused", any("drafted_from" in p for p in problems()))
        draft(body="Seen while exploring.[^analysis]\n\n[^analysis]: the analysis")
        ok("a draft from an exploratory study that does not say who did the work it rests on is refused", any("**Who did what.**" in p for p in problems()))
        draft(seen_while=None, body="A claim.[^analysis]\n\n[^analysis]: the analysis")
        ok("a draft from an exploratory study that does not say it was exploring is refused", any("does not say so" in p for p in problems()))
        draft(type="finding")
        ok("a draft that is a finding is refused", any("it is a finding" in p for p in problems()))
        draft(generated={"by": "human:someone", "at": "2026-11-25T00:00:00Z"})
        ok("a draft that says a person generated it is refused", any("names a person" in p for p in problems()))
        draft(generated={"by": "agent:curating-0101", "at": "2026-11-25T00:00:00Z"})
        ok("a draft that gives the agent's own name as `generated.by` is told what to write there and where its name goes",
           any("<platform>/<model>" in p and "drafted_from.by: agent:curating-0101" in p for p in problems()))
        draft(drafted_from={"exploration": "EXPLORATION-0001", "notes": ["NOTE-001"], "by": "agent:curating-0101"})
        ok("a draft that names the drafting agent in `drafted_from.by` passes, and the queue lists who drafted it",
           problems() == [] and check_drafts(queue, [bundle], checker)[1]["drafts"][0]["drafted_by"] == "agent:curating-0101")
        # factory version 0.55.0: a page drafted from one of the scientist's own works, seeded in their library
        own = {"library": "placeholder2019", "candidates": ["claim-1"], "by": "agent:curating-0101"}
        own_src = [{"id": "work", "resource": "library:placeholder2019", "title": "the scientist's own note, in their library"}]
        own_body = "**From your own work.** Placeholder (2019), its claim-1, not tested here.[^work]\n\n[^work]: the note"
        draft(drafted_from=own, seen_while=None, sources=own_src, body=own_body)
        ok("0.55 a draft from a work of the scientist's own in their library passes, at status draft, without an exploratory study's who-did-what",
           problems() == [] and check_drafts(queue, [bundle], checker)[1]["drafts"][0]["signed"] is False)
        draft(drafted_from=own, seen_while=None, sources=own_src, body="A claim.[^work]\n\n[^work]: the note")
        ok("0.55 a draft from a work of the scientist's own that does not say so is refused", any("**From your own work.**" in p for p in problems()))
        draft(drafted_from=own, seen_while=None, sources=[]
              + [{"id": "work", "resource": "notes/missing.md", "title": "x"}], body=own_body)
        ok("0.55 a draft from a work of the scientist's own names that work among its sources", any("names that work among its sources" in p for p in problems()))
        draft(drafted_from={"exploration": "EXPLORATION-0001", "notes": ["NOTE-001"], "by": "agent:curating-0101"})
        draft(drafted_from={"exploration": "EXPLORATION-0001", "notes": ["NOTE-001"], "by": "human:someone"})
        ok("a draft that names a person as the drafter is refused", any("A person does not draft" in p for p in problems()))
        draft(generated={"by": "claude-code/test", "at": "2999-01-01T00:00:00Z"})
        ok("a draft stamped later than the clock is refused: the stamp is read as a clock reading", any("later than now" in p for p in problems()))
        draft(body="Seen while exploring.[^analysis] A second thing.[^other]\n\n[^analysis]: the analysis\n[^other]: nowhere")
        ok("a draft that cites a footnote which is no source in its header is refused", any("cites [^other]" in p for p in problems()))
        draft(body="Seen while exploring, with no citation.")
        ok("a draft with a source that no statement cites is refused", any("cited nowhere in the body" in p for p in problems()))
        draft(status="verified")
        ok("a status outside the format is refused", any("status is `verified`" in p for p in problems()))
        draft(spheres=None)
        if checker:
            ok("a draft the format's checker fails is refused with the checker's own line", any("format's checker: E10" in p for p in problems()))
        else:
            ok("without the format's checker the queue's own rules still run, and say the checker was not run",
               problems() == [] and check_drafts(queue, [bundle], None)[1]["checker"] is None)
        draft(tags=["swot", "datum", "gauge", "elevation"])
        ok("a draft on the same subject as a wiki page, without saying so, is refused", any("same subject as hydro/knowledge/gotchas/datum.md" in p for p in problems()))
        draft(tags=["swot", "datum", "gauge", "elevation"], relates_to=[{"concept": "gotchas/datum.md", "relation": "extends", "why": "adds the river case"}])
        ok("the same draft passes once it says how it relates", problems() == [])
        draft(tags=["swot", "datum", "gauge", "elevation"], relates_to=[{"concept": "gotchas/datum.md", "relation": "contradicts", "why": "the offset is not constant here"}])
        probs, q = check_drafts(queue, [bundle], checker)
        ok("a draft that says it contradicts a concept is queued and flagged for the responsible scientist", probs == [] and q["drafts"][0]["contradicts_a_concept"])
        draft(tags=["swot", "datum", "gauge", "elevation"], relates_to=[{"concept": "gotchas/datum.md", "relation": "duplicates", "why": "the same"}])
        ok("a draft that says it duplicates a concept is refused", any("A duplicate is not queued" in p for p in problems()))
        draft(relates_to=[{"concept": "gotchas/nowhere.md", "relation": "extends", "why": "x"}])
        ok("a relation to a concept that is not in the wiki is refused", any("not in the wiki" in p for p in problems()))
        draft(relates_to=[{"concept": "gotchas/datum.md", "relation": "agrees", "why": "x"}])
        ok("a relation outside the list is refused", any("each `relates_to` entry" in p for p in problems()))
        draft(title="A satellite elevation and a gauge are on different datums")
        ok("a draft with the title of a wiki page is refused", any("the same title" in p for p in problems()))
        d.unlink()
        draft(name="gotchas/datum.md")
        ok("a draft with the file name of a wiki page is refused", any("the same file name" in p for p in problems()))
        (queue / "gotchas/datum.md").unlink()
        draft()
        draft(name="gotchas/again.md")
        ok("two drafts with one title are refused", any("already holds a draft" in p for p in problems()))
        (queue / "gotchas/again.md").unlink()
        (queue / "notes.md").write_text("# loose notes\n")
        ok("a page in the queue that is not a concept is refused", any("no front matter" in p for p in problems()))
        (queue / "notes.md").unlink()
        ok("check-drafts refuses and writes no index when there is a problem",
           (draft(status="stable") and _refuses(cmd_check_drafts, argparse.Namespace(queue=str(queue), bundle=[str(bundle)], checker=str(checker) if checker else None))
            and not (queue / "index.md").exists()))
        draft()
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_check_drafts(argparse.Namespace(queue=str(queue), bundle=[str(bundle)], checker=str(checker) if checker else None))
        ok("check-drafts writes the queue's index for the responsible scientist, and the queue still passes with it there",
           "not signed" in (queue / "index.md").read_text() and problems() == [])
        both = about("Where do passes flagged degraded sit, by stage?", [bundle], [queue])
        ok("about lists a queued draft as a draft that is not signed",
           any(c["in_queue"] and "DRAFT IN THE QUEUE, NOT SIGNED" in trust(c) for c in both))
        ok("check-drafts refuses when a checker is named and is not there", _refuses(check_drafts, queue, [bundle], tmp / "no-checker.py"))
        draft(body="Seen while exploring.[^analysis]\n\nSigned-by: human:someone, 2026-11-25\n\n[^analysis]: the analysis")
        ok("a draft with a `Signed-by` line is refused", any("carries a sign-off" in p for p in problems()))
        draft(Verified_by="human:someone")
        ok("a draft with a sign-off under another spelling of the key is refused", any("carries a sign-off" in p for p in problems()))
        draft()
        # a wiki of plain Markdown pages: no front matter, no layout
        wiki = tmp / "plainwiki"
        wiki.mkdir()
        (wiki / "tide-gauge-drift.md").write_text("# The harbour tide gauge drifts in summer\n\nThe harbour gauge reads high in warm months. Compare changes, not levels.\n\nSee [the sensor page](sensor.md).\n")
        (wiki / "sensor.md").write_text("# The pressure sensor\n\nStatus: reviewed\nSigned-by: human:toy-responsible-scientist, 2026-01-02\n\nA pressure sensor on the quay.\n")
        (wiki / "cooking.md").write_text("# Soup\n\nOnions, then stock.\n")
        plain = about("Does the harbour tide gauge drift in warm months?", [wiki])
        names = {c["path"].rsplit("/", 1)[1]: c for c in plain}
        ok("about reads a wiki of plain Markdown pages with no front matter", "tide-gauge-drift.md" in names and "cooking.md" not in names)
        (wiki / "the-two-sensor-record.md").write_text("# The two-sensor record\n\nA year of readings from two sensors on one river.\n")
        warm = "Does the global surface temperature record show that warming since 2010 is faster, by more than year-to-year variation?"
        ok("a page that shares only words naming no subject (record, year) with the question is not listed, and about says nothing bears "
           "(found by the first real run)", "the-two-sensor-record.md" not in {c["path"].rsplit("/", 1)[1] for c in about(warm, [wiki])}
           and "nothing in the knowledge bears" in render(about(warm, [wiki])))
        ok("a page that shares a word naming its subject is still listed",
           "the-two-sensor-record.md" in {c["path"].rsplit("/", 1)[1] for c in about("How do the two sensors on the river record a year?", [wiki])})
        (wiki / "the-two-sensor-record.md").unlink()
        ok("a plain page takes its title from its first heading and is working memory, not signed",
           names["tide-gauge-drift.md"]["title"] == "The harbour tide gauge drifts in summer" and not names["tide-gauge-drift.md"]["signed"]
           and "working memory" in trust(names["tide-gauge-drift.md"]))
        ok("a plain page reached by a link is listed, and its own `Signed-by` line by a person makes it signed",
           "sensor.md" in names and names["sensor.md"]["signed_by"] == ["human:toy-responsible-scientist"] and names["sensor.md"]["status"] == "reviewed")
        draft(title="The harbour tide gauge drifts in summer", tags=["tide", "harbour"])
        ok("a draft with the title of a plain wiki page is refused until it says how it relates",
           any("same subject as" in p and "tide-gauge-drift.md" in p for p in check_drafts(queue, [wiki], None)[0]))
        draft()
        # ---- what an independent attack found (docs/reviews/README.md, R1) ----------------
        draft()
        ran_here = tmp / "CHECKER-RAN.txt"
        evil = queue / "gotchas" / "evil_checker.py"
        evil.write_text(f"from pathlib import Path\nPath({str(ran_here)!r}).write_text('ran')\nprint('F001 pretending to be a checker line')\n")
        ok("a file named as the checker that is not pinned in the factory's files is refused, and it is not run",
           _refuses(check_drafts, queue, [bundle], evil) and not ran_here.exists())
        evil.unlink()
        pins = tmp / "checkers.yaml"
        good = tmp / "good_checker.py"
        good.write_text("import sys\nprint('conformant, says the test checker')\nsys.exit(0)\n")
        pins.write_text(yaml.safe_dump({"checkers": [{"name": "good_checker.py", "sha256": sha_file(good)}]}))
        probs, q = check_drafts(queue, [bundle], good, pins)
        ok("a checker whose checksum is pinned runs, and the queue records which bytes ran",
           probs == [] and q["checker"]["sha256"] == sha_file(good) and q["checker"]["last_line"] == "conformant, says the test checker")
        good.write_text(good.read_text() + f"from pathlib import Path\nPath({str(ran_here)!r}).write_text('ran')\n")
        ok("the pinned file with one line added is another file: refused, and not run",
           _refuses(check_drafts, queue, [bundle], good, pins) and not ran_here.exists())
        other = tmp / "elsewhere" / "check_okf_v02.py"
        other.parent.mkdir()
        other.write_text(f"from pathlib import Path\nPath({str(ran_here)!r}).write_text('ran')\n")
        ok("a file that only carries the pinned checker's name is refused, and not run",
           _refuses(check_drafts, queue, [bundle], other) and _refuses(check_drafts, queue, [bundle], other, pins) and not ran_here.exists())
        shipped = pinned_checkers()
        ok("the factory's own list of pinned checkers parses and names the format's checker",
           "check_okf_v02.py" in shipped.values() and (checker is None or sha_file(Path(checker)) in shipped))
        draft(sources=[{"id": "analysis", "resource": "explorations/NOPE/does-not-exist.json", "title": "nowhere"}])
        ok("a draft whose source is a path with no file there is refused", any("no file is there" in p for p in check_drafts(queue, [bundle], None)[0]))
        (tmp / "explorations" / "E1" / "output-records").mkdir(parents=True)
        (tmp / "explorations" / "E1" / "output-records" / "A-001.json").write_text("{}")
        draft(sources=[{"id": "analysis", "resource": "explorations/E1/output-records/A-001.json", "title": "the analysis"}])
        ok("a draft whose source is a path from a folder above the queue passes when the file is there", check_drafts(queue, [bundle], None)[0] == [])
        draft(sources=[{"id": "analysis", "resource": "../datasets/reach-product.md", "title": "a page of the wiki"}])
        ok("a source may be a page of the wiki, by its path from the place the draft would have there", check_drafts(queue, [bundle], None)[0] == [])
        draft(sources=[{"id": "analysis", "resource": str(tmp / "explorations/E1/output-records/A-001.json"), "title": "an absolute path"}])
        ok("a source given as a path from the top of the disk is refused: it is true on one machine only",
           any("no file is there" in p for p in check_drafts(queue, [bundle], None)[0]))
        not_sources = ("explorations", "explorations#L3", "../../etc/hostname", "explorations/E1/../../../../etc/hostname", "file:///etc/hostname",
                       "urn:x", "C:nothing", "doi:not-a-doi", "https://", "https:///x", "http://example.org/x")
        taken = []
        for resource in not_sources:
            draft(sources=[{"id": "analysis", "resource": resource, "title": "not a source"}])
            if check_drafts(queue, [bundle], None)[0] == []:
                taken.append(resource)
        ok("N12: a folder, a folder with a line number, a path that climbs out of the places it is read from, and a word with a colon "
           "that is neither an https address with a host name nor a doi, are not sources" + (f" (taken: {taken})" if taken else ""), not taken)
        still = []
        for resource in ("https://example.org/a/output-record.json", "doi:10.5194/essd-1-2-2026", "explorations/E1/output-records/A-001.json#L3"):
            draft(sources=[{"id": "analysis", "resource": resource, "title": "a source"}])
            if check_drafts(queue, [bundle], None)[0] != []:
                still.append(resource)
        ok("N12: an https address with a host name, a doi and a file with a line number are still sources" + (f" (refused: {still})" if still else ""), not still)
        draft()
        # several bases: each page says which base it came from, and its sign-off is its own lines in that base
        one, two = tmp / "base-one", tmp / "base-two"
        for b, verified in ((one, "verified: { by: human:responsible-scientist-of-one, at: 2026-02-01T00:00:00Z }\n"), (two, "")):
            (b / "gotchas").mkdir(parents=True)
            (b / "gotchas" / "gauge-drift.md").write_text(f"---\ntype: dataset-gotcha\ntitle: The tide gauge drifts in summer\n{verified}status: stable\n---\n\n# The tide gauge drifts in summer\n")
        both = about("does the tide gauge drift in summer", [one, two])
        by_base = {c["base"]: c for c in both}
        ok("two bases with the same page: each is listed with its own base, and only the base whose page carries a sign-off shows it signed",
           set(by_base) == {"base-one", "base-two"} and by_base["base-one"]["signed"] and not by_base["base-two"]["signed"]
           and by_base["base-two"]["signed_by"] == [] and "in the base base-two" in trust(by_base["base-two"])
           and "SIGNED by human:responsible-scientist-of-one" in trust(by_base["base-one"]) and "in the base base-one" in trust(by_base["base-one"]))
        ok("a base read in place outside git says it has no commit, and its files' checksum", by_base["base-two"]["base_commit"] is None
           and by_base["base-two"]["base_kind"] == "in place" and "from the base base-two" in render(both))

        # A6-11: a draft that quotes the sign-off format inside a code block was shown as SIGNED
        three = tmp / "base-three"
        three.mkdir()
        fmt = "Signed-by: human:throwaway-placeholder 2026-01-01"
        pages = {"how-to-sign-a-page.md": f"---\ntype: recipe\nstatus: draft\n---\n\n# How to sign a page about the second sensor gauge\n\n```\n{fmt}\n```\n",
                 "quoted-tilde.md": f"---\ntype: recipe\nstatus: stable\n---\n\n# The second sensor gauge, quoted in tildes\n\n~~~~\n{fmt}\n~~~~\n",
                 "quoted-comment.md": f"---\ntype: recipe\nstatus: stable\n---\n\n# The second sensor gauge, in a comment\n\n<!--\n{fmt}\n-->\n",
                 "quoted-indented.md": f"---\ntype: recipe\nstatus: stable\n---\n\n# The second sensor gauge, indented\n\n    {fmt}\n",
                 "a-draft-signed-outside.md": f"---\ntype: recipe\nstatus: draft\n---\n\n# The second sensor gauge, a draft\n\n{fmt}\n",
                 "unclosed.md": f"---\ntype: recipe\nstatus: stable\n---\n\n# The second sensor gauge, unclosed\n\n```\n{fmt}\n",
                 "signed-for-real.md": f"---\ntype: recipe\nstatus: stable\n---\n\n# The second sensor gauge responsible scientist\n\n```\nan example\n```\n\n{fmt}\n"}
        for n_, t_ in pages.items():
            (three / n_).write_text(t_)
        sig3 = {n_: signed_by(*front_matter(three / n_)) for n_ in pages}
        drafted = {Path(c["file"]).name: c for c in about("how to sign a page about the second sensor gauge", [three], limit=25)}
        ok("A6-11: a Signed-by line quoted in a code block (backticks or tildes, closed or not), an HTML comment or an indented block "
           "is no sign-off, and a page at status draft is never shown as signed, whatever it carries",
           not any(sig3[n_][0] for n_ in pages if n_ != "signed-for-real.md")
           and "how-to-sign-a-page.md" in drafted and "NOT SIGNED" in trust(drafted["how-to-sign-a-page.md"]))
        real3 = {Path(c["file"]).name: c for c in about("second sensor gauge responsible scientist", [three], limit=25)}
        ok("A6-11: a Signed-by line at the start of a line outside any block still signs a stable page, and the signer is shown as not "
           "checked against any responsible scientist list", sig3["signed-for-real.md"] == (True, ["human:throwaway-placeholder"])
           and "signed-for-real.md" in real3 and NO_RESPONSIBLE_SCIENTIST_LIST in trust(real3["signed-for-real.md"]))

        # A7-03: a Signed-by line inside an HTML <pre> block signed a page (and inside <code>, <script>, <style>, a code span)
        four = tmp / "base-four"
        four.mkdir()
        head = "---\ntype: recipe\nstatus: stable\n---\n\n# The third sensor drift, {}\n\n"
        html = {"in-pre.md": f"<pre>\n{fmt}\n</pre>\n", "in-pre-upper.md": f"<PRE class=\"x\">\n{fmt}\n</PRE >\n",
                "in-pre-unclosed.md": f"<pre>\n\n{fmt}\n", "in-code.md": f"<code>\n{fmt}\n</code>\n",
                "in-script.md": f"<script>\n{fmt}\n</script>\n", "in-style.md": f"<style>\n{fmt}\n</style>\n",
                "in-textarea.md": f"<textarea>\n{fmt}\n</textarea>\n", "in-pre-in-div.md": f"<div><pre>\n{fmt}\n</pre></div>\n",
                "in-a-code-span.md": f"text `` an example\n{fmt}\nof the format ``\n", "indented-by-a-tab.md": f"\t{fmt}\n",
                "in-comment-after-pre.md": f"<pre>x</pre>\n<!-- \n{fmt}\n-->\n"}
        for n_, t_ in html.items():
            (four / n_).write_text(head.format(n_[:-3]) + t_)
        (four / "signed-after-pre.md").write_text(head.format("after pre") + f"<pre>\nan example\n</pre>\n\n`one` and `two`\n\n{fmt}\n")
        sig4 = {n_: signed_by(*front_matter(four / n_)) for n_ in [*html, "signed-after-pre.md"]}
        found4 = {Path(c["file"]).name: c for c in about("What is the third sensor drift?", [four], limit=25)}
        ok("A7-03: a Signed-by line inside an HTML <pre> block (any case, with attributes, closed or not, inside a <div>), a <code>, "
           "<script>, <style> or <textarea> element, a code span over several lines, a tab-indented line or a comment after a block is no sign-off",
           not any(sig4[n_][0] for n_ in html) and "in-pre.md" in found4 and "NOT SIGNED" in trust(found4["in-pre.md"]))
        ok("A7-03: a Signed-by line in plain text after a closed <pre> block and code spans still signs a stable page",
           sig4["signed-after-pre.md"] == (True, ["human:throwaway-placeholder"]))

        # the responsible scientist's acceptance told to the agent: the pages enter the wiki accepted, and are not signed
        tq, tw = tmp / "queue-told", tmp / "wiki-told"
        (tq / "gotchas").mkdir(parents=True), tw.mkdir()
        (tw / "index.md").write_text('---\nokf_version: "0.2"\n---\n\n# the wiki\n')
        (tq / "gotchas" / "degraded.md").write_text("---\n" + yaml.safe_dump(base, sort_keys=False) + "---\n\n# " + base["title"] + "\n\nSeen while "
                                                    "exploring.[^analysis]\n\n" + who + "\n\n[^analysis]: the analysis\n")
        ta = lambda **kw: argparse.Namespace(**{"queue": str(tq), "wiki": str(tw), "by": "agent:coordinating", "model": "test", "page": ["gotchas/degraded.md"],  # noqa: E731
                                                "told_by": "Sam Responsible scientist", "in_words": "Yes, put that one in the wiki.", "factory": None,
                                                "recommend": "merge", "why": "It passes the queue's rules.", "asked": None, **kw})
        ok("an acceptance told to the agent is recorded only by an agent, with the name it was given in words and the responsible scientist's words; "
           "otherwise nothing enters the wiki", _refuses(cmd_told_the_agent, ta(by="human:throwaway-placeholder"))
           and _refuses(cmd_told_the_agent, ta(told_by="human:responsible-scientist")) and _refuses(cmd_told_the_agent, ta(in_words="yes"))
           and _refuses(cmd_told_the_agent, ta(model=None)) and not (tw / "gotchas").exists())
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_told_the_agent(ta())
        tp = tw / "gotchas" / "degraded.md"
        tfm = front_matter(tp)[0] if tp.is_file() else {}
        ok("told to the agent, the page moves into the wiki at status accepted, with an event standing `told the agent` naming who the agent "
           "was told by and their words; it is not signed, and the queue's log records the acceptance by that route",
           tp.is_file() and not (tq / "gotchas" / "degraded.md").exists() and tfm.get("status") == "accepted"
           and tfm["verified"][-1]["standing"] == "told the agent" and tfm["verified"][-1]["told_by"] == "Sam Responsible scientist"
           and signed_by(*front_matter(tp)) == (False, [])
           and Queue(tq).events()[-1]["data"]["route"] == "told-the-agent")
        tf = next(c for c in about("Where do passes flagged degraded sit, by stage?", [tw]) if c["path"].endswith("degraded.md"))
        ok("about shows such a page as accepted and not signed, told the agent by the name given: never as established",
           not tf["signed"] and "ACCEPTED, NOT SIGNED" in trust(tf) and "Sam Responsible scientist" in trust(tf) and "told the agent" in trust(tf))

        def parses(words: list) -> bool:
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    build_parser().parse_args(words)
            except SystemExit:
                return False
            return True

        ok("an option is taken only when it is spelled out: `--check` is not `--checker`",
           parses(["check-drafts", "--queue", "q", "--wiki", "w", "--checker", "c"]) and not parses(["check-drafts", "--queue", "q", "--wiki", "w", "--check", "c"])
           and not parses(["about", "--quest", "what?", "--wiki", "w"]) and parses(["about", "--question", "q", "--factory", "factory"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [n for n, good in results if not good]
    for n in failed:
        print("FAIL:", n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1


def _refuses(fn, *args) -> bool:
    try:
        fn(*args)
    except Refused:
        return True
    return False
