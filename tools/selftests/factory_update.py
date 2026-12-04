# The self-test of tools/factory_update.py, moved out of it unchanged. Not a tool and not a module of its own: `factory_update.py
# selftest` (or the first use of one of the names below by another tool's self-test or an example) runs this file from
# its source text in factory_update.py's own globals, so every name here is the tool's, as it was when this stood in the file.

# ---------------------------------------------------------------- self-test
def selftest() -> int:
    results = []

    def check(name: str, ok) -> None:
        results.append((name, bool(ok)))

    root = HERE.parent
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        t = Path(t).resolve()
        ident = "selftest <s@example.invalid>"
        g = lambda repo, *w: run_git(*w, cwd=repo, identity=ident)  # noqa: E731

        def commit(repo: Path, msg: str) -> str:
            g(repo, "add", "-A")
            g(repo, "commit", "-q", "-m", msg)
            return g(repo, "rev-parse", "HEAD").stdout.decode().strip()

        def edit(p: Path, old: str, new: str) -> None:
            s = p.read_text()
            assert old in s, (p, old)
            p.write_text(s.replace(old, new, 1))

        def record(log: Path, version: str, change: str, acts_of: Path | None = None) -> None:
            spec = yaml.safe_load((acts_of or log.parent / "factory.yaml").read_text())
            with log.open("a") as f:
                f.write(json.dumps({"at": sf.now(), "by": "agent:coordinating", "problem_class": "a test", "change": change, "rationale": "x",
                                    "predicted": "it is valid", "observed": None,
                                    "context": {"definition_version": version, "acts_sha256": cf.acts_sha256(spec)}}) + "\n")

        # upstream: a throwaway repository holding this factory, the tools, the methods and the system trial's plan
        up = t / "upstream"
        for part in ("factory", "tools", "methods"):
            shutil.copytree(root / part, up / part, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(root / "examples" / "stand-alone" / "system-trial", up / "examples" / "stand-alone" / "system-trial")
        g(up, "init", "-q", "-b", "main")
        commit(up, "upstream at its current version")

        def study_repo(name: str, local: bool = True, src: Path | None = None) -> Path:
            """A study repository made the way docs/FIRST-STUDY.md says: a copy, its repository named, a local version, recorded, pinned."""
            r, src = t / name, src or up
            here_version = str(yaml.safe_load((src / "factory" / "factory.yaml").read_text())["version"])
            for part in ("factory", "tools", "methods"):
                shutil.copytree(src / part, r / part)
            shutil.copytree(src / "examples", r / "examples")
            g(r, "init", "-q", "-b", "main")
            if local:
                fy = r / "factory" / "factory.yaml"
                fy.write_text(fy.read_text().replace("example-org/example-studies", "owner/my-science"))
                edit(fy, f"version: {here_version} ", f"version: {here_version}+local.1 ")
                record(r / "factory" / LOG, f"{here_version}+local.1", "the repository is named")
            head = g(src, "rev-parse", "HEAD").stdout.decode().strip()
            got = cmd_pin(argparse.Namespace(repo=str(r), source=str(src), at=None))
            check(f"{name}: the pin names the source, the version, the commit and both checksums", got["pin"]["commit"] == head and got["pin"]["version"] == here_version
                  and len(got["pin"]["definition_sha256"]) == 64 and not got["tools_differ_here"])
            commit(r, "the factory, copied and pinned")
            return r

        def upstream_moves(new_version: str, change) -> str:
            fy = up / "factory" / "factory.yaml"
            was = str(yaml.safe_load(fy.read_text())["version"])
            edit(fy, f"version: {was} ", f"version: {new_version} ")
            change()
            record(up / "factory" / LOG, new_version, f"Factory version {new_version}: a change upstream.")
            return commit(up, f"upstream {new_version}")

        def args(r: Path, **k) -> argparse.Namespace:
            return argparse.Namespace(**{"repo": str(r), "source": str(up), "to": None, "by": "human:throwaway-placeholder", "model": None, "branch": None,
                                         "carry_on_old_version": None, "body_out": None, "git_identity": ident, **k})

        # 1. no conflict: upstream changed an agent's file; this repository named itself
        plain_repo = study_repo("plain")
        old_branch_repo = study_repo("old-branch")  # for 0.57.0's check below, copied before upstream moves
        check("before upstream moves, status says the source has not moved and nothing is to update",
              (lambda s: not s["moved"] and not s["update_needed"])(cmd_status(args(plain_repo))))
        review = up / "factory" / "agents" / "review" / "agent.md"
        v1 = upstream_moves("0.90.0", lambda: review.write_text(review.read_text() + "\nA sentence added upstream.\n"))
        s = cmd_status(args(plain_repo))
        check("status: the source has moved, the agent's file comes from upstream, the repository's name is kept, and nothing conflicts",
              s["moved"] and s["update_needed"] and "agents/review/agent.md" in s["factory"]["from_upstream"] and not s["refused"]
              and {"field": "procedure.platform.repository", "value": '"owner/my-science"'} in s["factory"]["fields_kept_here"]
              and s["version_after"] == "0.90.0+local.1" and [r["version"] for r in s["change_log"]["upstream_records"]] == ["0.90.0"])
        done = cmd_update(args(plain_repo))
        fy = yaml.safe_load((plain_repo / "factory" / "factory.yaml").read_text())
        pin = yaml.safe_load((plain_repo / PIN).read_text())
        check("update with no conflict: on a new branch, the agent's file is upstream's, the acts name this repository, the version is local "
              "to upstream's, and the pin moved", not done["refused"] and done["branch"] == "factory-update/0.90.0"
              and (plain_repo / "factory" / "agents" / "review" / "agent.md").read_bytes() == review.read_bytes()
              and fy["procedure"]["platform"]["repository"] == "owner/my-science" and fy["version"] == "0.90.0+local.1"
              and pin["commit"] == v1 and pin["version"] == "0.90.0"
              and g(plain_repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.decode().strip() == "factory-update/0.90.0")
        check("the merged factory is valid, said by its own tools", done["check"]["result"] == "valid")
        logged = log_lines((plain_repo / "factory" / LOG).read_bytes())
        check("the change log is this repository's, then upstream's new record, then the update's own, which predicts and leaves the outcome for after",
              logged[:len(log_lines(g(plain_repo, "show", f"main:factory/{LOG}").stdout))] == log_lines(g(plain_repo, "show", f"main:factory/{LOG}").stdout)
              and json.loads(logged[-2])["context"]["definition_version"] == "0.90.0" and json.loads(logged[-1])["observed"] is None
              and json.loads(logged[-1])["context"]["definition_version"] == "0.90.0+local.1")
        body = done["body"]
        check("the description is the summary of old against new and the change-log records between the two, in plain words",
              "## What this change does to the factory" in body and "The factory's version goes from" in body
              and "agents/review/agent.md" in body and "**0.90.0**" in body and "Factory version 0.90.0: a change upstream." in body
              and "`procedure.platform.repository` stays \"owner/my-science\"" in body and "**valid**" in body)
        check("the description begins with the layered top every request has, readable at a glance, the recommendation labelled as the "
              "update tool's reading of its own check, since the workflow, not an agent, ran it",
              body.startswith("# Update the factory from ") and not sf.common.top_problems(body)
              and "**Approve and merge** (the update tool's reading, not a person's decision)" in sf.common.summary_part(body)
              and "## What the update tool recommends, and why" in body)
        check("the work tree is clean after the update: everything is in one commit on the branch", not g(plain_repo, "status", "--porcelain").stdout.strip())
        g(plain_repo, "switch", "-q", "main")
        check("an update is not made twice for the same version", any("exists" in r for r in cmd_update(args(plain_repo))["refused"]))
        # factory version 0.57.0: a branch named factory-update, left by an older update, does not stop the next (git cannot make
        # factory-update/<version> beside it); the update takes factory-update-<version>, and a refusal says to name another with --branch
        g(old_branch_repo, "branch", "factory-update")
        done = cmd_update(args(old_branch_repo))
        check("0.57 an update in a repository that holds a branch named factory-update goes on factory-update-<version>",
              not done["refused"] and done["branch"] == "factory-update-0.90.0")
        g(old_branch_repo, "switch", "-q", "main")
        check("0.57 an update already on a branch is refused with a word on --branch",
              any("--branch" in r for r in cmd_update(args(old_branch_repo))["refused"]))

        # 1b. a study repository copied before factory version 0.34.0, whose registration, sign-off and decision each named its repository:
        # the update carries this repository's own values into the one platform block, and refuses values that differ
        old_up = t / "upstream-before-the-platform-block"
        shutil.copytree(up, old_up, ignore=shutil.ignore_patterns(".git"))
        ofy = old_up / "factory" / "factory.yaml"
        now_text = ofy.read_text()
        head_, rest_ = now_text.split("\n  platform:\n", 1)
        plat_lines, after_ = rest_.split("\n  acts_by_people:\n", 1)
        plat_lines = plat_lines.split("\n")
        old_text = head_ + "\n  acts_by_people:\n" + after_
        as_act = "".join("  " + ln + "\n" for ln in plat_lines)
        registration_route = next(ln for ln in old_text.split("\n") if ln.startswith("      route: pull-request ")) + "\n"
        old_text = old_text.replace(registration_route, registration_route + as_act, 1)
        old_text = old_text.replace("      route: pull-request\n      shows: [the question, what the unblinding showed",
                                    "      route: pull-request\n" + as_act + "      shows: [the question, what the unblinding showed", 1)
        # a copy of that time had a decision that was a comment, with no fallback (the decision as a pull request came in 0.39.0)
        so_route = next(ln for ln in old_text.split("\n") if ln.startswith("    route: told-the-agent ")) + "\n"
        old_text = old_text.replace(so_route, "    route: comment\n" + "".join(ln + "\n" for ln in plat_lines if ln.lstrip().startswith(("harness:", "repository:"))), 1)
        old_text = "".join(ln for ln in old_text.splitlines(keepends=True) if not ln.startswith("    fallback: "))
        old_text = set_version(old_text, "0.80.0")
        ofy.write_text(old_text)
        old_spec = yaml.safe_load(old_text)
        record(old_up / "factory" / LOG, "0.80.0", "Factory version 0.80.0: the acts each name their platform.")
        g(old_up, "init", "-q", "-b", "main")
        commit(old_up, "upstream before the platform block")
        carried = study_repo("before-the-platform-block", src=old_up)
        acts_here = cf.acts_sha256(yaml.safe_load((carried / "factory" / "factory.yaml").read_text()))
        differ = study_repo("before-the-platform-block-differing", src=old_up)
        dfy = differ / "factory" / "factory.yaml"
        dfy.write_text(dfy.read_text().replace("      approvals: 1 ", "      approvals: 2 ", 1))
        commit(differ, "two approvals for the registration here, one for the sign-off")
        ofy.write_text(set_version(now_text, "0.81.0"))
        record(old_up / "factory" / LOG, "0.81.0", "Factory version 0.81.0: one platform block.")
        commit(old_up, "upstream with one platform block")
        done = cmd_update(args(carried, source=str(old_up)))
        cfy_ = yaml.safe_load((carried / "factory" / "factory.yaml").read_text())
        check("a study repository on the layout before the platform block, its repository named under the registration, the sign-off and the "
              "decision: the update writes it once in procedure.platform, keeps nothing else, and the merged factory is valid with the "
              "same acts' checksum as before the update",
              old_spec["procedure"]["acts_by_people"]["register"]["repository"] == "example-org/example-studies" and "platform" not in old_spec["procedure"]
              and not done["refused"] and done["factory"]["fields_kept_here"] == [{"field": "procedure.platform.repository", "value": '"owner/my-science"'}]
              and cfy_["procedure"]["platform"]["repository"] == "owner/my-science"
              and not any("repository" in a_ for a_ in cfy_["procedure"]["acts_by_people"].values()) and "repository" not in cfy_["procedure"]["decision"]
              and done["check"]["result"] == "valid" and cf.acts_sha256(cfy_) == acts_here
              and "`procedure.platform.repository` stays \"owner/my-science\"" in done["body"])
        s = cmd_status(args(differ, source=str(old_up)))
        check("one whose registration and sign-off named different approvals is refused, naming the field and each value, and writes nothing",
              s["refused"] and any("`procedure.platform.approvals` is written once" in c["why"] and "`procedure.acts_by_people.register.approvals` 2" in c["why"]
                                   and "`procedure.acts_by_people.sign-off.approvals` 1" in c["why"] for c in s["factory"]["conflicts"])
              and g(differ, "status", "--porcelain").stdout.strip() == b"")

        # 2. a local edit kept: this repository edited a skill; upstream changed something else
        kept_repo = study_repo("kept")
        skill = kept_repo / "factory" / "skills" / "read-what-is-known" / "SKILL.md"
        skill.write_text(skill.read_text() + "\nA local sentence of this repository.\n")
        commit(kept_repo, "a local edit to a skill")
        tmpl = up / "factory" / "templates" / "request.md"
        v2 = upstream_moves("0.91.0", lambda: tmpl.write_text(tmpl.read_text() + "\nA line added upstream.\n"))
        done = cmd_update(args(kept_repo))
        check("update with a local edit kept: the skill keeps this repository's sentence, the template is upstream's, and both are said",
              not done["refused"] and "A local sentence of this repository." in skill.read_text()
              and (kept_repo / "factory" / "templates" / "request.md").read_bytes() == tmpl.read_bytes()
              and "skills/read-what-is-known/SKILL.md" in done["factory"]["kept_here"] and "edited here, unchanged upstream, kept" in done["body"]
              and done["check"]["result"] == "valid" and done["to"]["commit"] == v2)

        # 3. a conflict refused: both sides changed the number of approvals the registration needs
        clash_repo = study_repo("clash")
        cfy = clash_repo / "factory" / "factory.yaml"
        edit(cfy, "approvals: 1 ", "approvals: 2 ")
        commit(clash_repo, "two approvals here")
        v3 = upstream_moves("0.92.0", lambda: edit(up / "factory" / "factory.yaml", "approvals: 1 ", "approvals: 3 "))
        was = cfy.read_bytes()
        done = cmd_update(args(clash_repo))
        c = [x for x in done["factory"]["conflicts"] if x.get("field") == "procedure.platform.approvals"]
        check("update with a conflict is refused, naming the field and its three values, and writes nothing and makes no branch",
              done["refused"] and len(c) == 1 and (c[0]["base"], c[0]["here"], c[0]["upstream"]) == ("1", "2", "3") and done["branch"] is None
              and cfy.read_bytes() == was and g(clash_repo, "branch", "--list", "factory-update/*").stdout.strip() == b"")
        check("in plain words the conflict says where the field stood at the pin, here and upstream", "at the pin 1, here 2, upstream 3" in in_words(done))
        edit(cfy, "approvals: 2 ", "approvals: 3 ")
        commit(clash_repo, "take upstream's number")
        done = cmd_update(args(clash_repo))
        check("made the same as upstream's, the field no longer conflicts and the update goes through, every comment of upstream's text kept",
              not done["refused"] and done["to"]["commit"] == v3 and "approvals: 3 " in cfy.read_text()
              and [ln for ln in cfy.read_text().splitlines() if ln.lstrip().startswith("#")]
              == [ln for ln in (up / "factory" / "factory.yaml").read_text().splitlines() if ln.lstrip().startswith("#")])

        # 4. refused because a study is registered and not closed
        registered_repo = study_repo("registered")
        sf.Study.default_model, sf.Study.default_route, sf.PLATFORM_CALL = "selftest-model", sf.PRACTICE, sf._dead_platform
        study = sf._fresh(registered_repo / "studies", "S1", start=sf.A(id="S1", question=sf.PLAN["question"], by="agent:coordinating"))
        sf.cmd_test(study, sf.A(what="simulation-study", by="agent:analyst"))
        sf.cmd_test(study, sf.A(what="working-data", by="agent:analyst"))
        sf.cmd_registration(study, sf.A(by="human:throwaway-placeholder", evidence=sf.URL, local_practice=True))
        commit(registered_repo, "a study, registered")
        v4 = upstream_moves("0.93.0", lambda: review.write_text(review.read_text() + "\nAnother sentence.\n"))
        done = cmd_update(args(registered_repo))
        check("update refused because a study is registered and not closed, saying that a registered study is bound to its factory",
              done["refused"] and any("studies/S1 is registered and not closed" in r and "bound to its factory" in r for r in done["refused"])
              and done["branch"] is None)
        before = g(registered_repo, "rev-parse", "HEAD").stdout.decode().strip()
        done = cmd_update(args(registered_repo, carry_on_old_version=["studies/S1"]))
        pin = yaml.safe_load((registered_repo / PIN).read_text())
        check("carried on its old version by a person's explicit choice, the update goes through and the pin names the study and the commit before",
              not done["refused"] and pin["carried_on_old_version"] == [{"study": "studies/S1", "version": study.last("registration.recorded")["data"]["definition"]["version"],
                                                                        "definition_sha256": study.last("registration.recorded")["data"]["definition"]["sha256"],
                                                                        "commit_before_update": before}]
              and "a person carried it on that version" in done["body"] and done["to"]["commit"] == v4)
        check("an unknown study cannot be carried", any("not a registered study" in r for r in cmd_status(args(registered_repo, carry_on_old_version=["studies/NOPE"]))["refused"]))
        # A6-21: a study kept deeper than studies/NAME, or outside studies/, was not seen, and an update or a bump went through
        deep_repo = study_repo("deep")
        for where_ in ("studies/group/S2", "elsewhere/S3"):
            (deep_repo / where_).parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(study.d, deep_repo / where_)
        found_ = {x["study"] for x in registered_studies(deep_repo)}
        check("A6-21: a registered study is found wherever its log is kept: studies/group/S2 and elsewhere/S3 both block an update",
              found_ == {"studies/group/S2", "elsewhere/S3"}
              and {"studies/group/S2", "elsewhere/S3"} <= {r.split(" is registered")[0] for r in cmd_status(args(deep_repo))["refused"]})

        # 4b. upstream summarises its old change-log records in one baseline record: the update reads past it, and a log
        # rewritten without one is refused
        summed_repo = study_repo("summed")
        ulog = up / "factory" / LOG
        kept_log = ulog.read_text()
        old = log_lines(kept_log.encode())
        base_rec = json.dumps({"at": sf.now(), "by": "agent:coordinating", "problem_class": "old records", "change": "Baseline.",
                               "rationale": "x", "predicted": "x", "observed": "x", "context": {"records_summarised": len(old) - 1}, "log_event": 0})
        ulog.write_text(base_rec + "\n" + old[-1] + "\n")
        v5 = upstream_moves("0.93.5", lambda: None)
        s5 = cmd_status(args(summed_repo))
        check("upstream's old change-log records summarised in one baseline record: the update reads past it and takes the new record only",
              not s5["refused"] and s5["to"]["commit"] == v5 and [r["version"] for r in s5["change_log"]["upstream_records"]] == ["0.93.5"])
        ulog.write_text("\n".join(old[1:]) + "\n")
        record(ulog, "0.93.6", "Factory version 0.93.6: a change upstream.")
        commit(up, "upstream rewrote its log")
        check("a change log rewritten upstream without a baseline record is refused",
              any("rewritten upstream" in r for r in cmd_status(args(summed_repo))["refused"]))
        ulog.write_text(kept_log)
        record(ulog, "0.93.7", "Factory version 0.93.7: the log as it was, and a change upstream.")
        commit(up, "upstream puts its log back")

        # 5. what the description says, and a tool edited here
        tool_repo = study_repo("tools")
        (tool_repo / "tools" / "sandbox.py").write_text((tool_repo / "tools" / "sandbox.py").read_text() + "\n# a local edit\n")
        commit(tool_repo, "a tool edited here")
        upstream_moves("0.94.0", lambda: (up / "tools" / "sandbox.py").write_text((up / "tools" / "sandbox.py").read_text() + "\n# upstream\n"))
        s = cmd_status(args(tool_repo))
        check("a tool edited here and changed upstream is a conflict: a tool is not edited in a study repository",
              any(c["file"] == "sandbox.py" and "a tool is not edited here" in c["why"] for c in s["tools"]["conflicts"]) and s["refused"])
        none = study_repo("unedited", local=False)
        v6 = upstream_moves("0.95.0", lambda: tmpl.write_text(tmpl.read_text() + "\nOne more line.\n"))
        done = cmd_update(args(none, to=v6))
        check("a repository with no edits of its own takes upstream's version as it is, and says nothing was kept",
              not done["refused"] and yaml.safe_load((none / "factory" / "factory.yaml").read_text())["version"] == "0.95.0"
              and "Nothing: this repository had not edited its copy." in done["body"])
        tampered = study_repo("tampered")
        p_ = yaml.safe_load((tampered / PIN).read_text())
        p_["definition_sha256"] = "0" * 64
        (tampered / PIN).write_text(pin_text(p_))
        check("a pin whose checksum is not the tree at its commit is refused", any("not the trees the pin names" in r for r in cmd_status(args(tampered))["refused"]))
        check("the JSON keys are the ones the docstring documents", set(cmd_status(args(tampered))) == {
            "schema", "repository", "pin", "from", "to", "moved", "update_needed", "factory", "tools", "change_log", "registered_studies", "refused",
            "version_after", "branch", "commit", "check", "body", "says"})
        cli = subprocess.run([sys.executable, str(Path(__file__).resolve()), "status", "--repo", str(none), "--source", str(up), "--json"],
                             capture_output=True, text=True, env=tool_env())
        check("the command prints the JSON, and says the source has not moved since the update", cli.returncode == 0
              and json.loads(cli.stdout)["schema"] == SCHEMA and json.loads(cli.stdout)["moved"] is False)
        # factory version 0.47.0: a pin made from a local clone names that clone, as well as the repository it was cloned from
        g(up, "remote", "add", "origin", "https://example.invalid/the-factory.git")
        r = t / "from-a-clone"
        for part in ("factory", "tools", "methods"):
            shutil.copytree(up / part, r / part)
        g(r, "init", "-q", "-b", "main")
        got = cmd_pin(argparse.Namespace(repo=str(r), source=str(up), at=None))
        check("0.47 pin: a pin made from a local clone records the clone's path it was copied from, beside the repository the clone came "
              "from, and says both", got["pin"].get("clone") == str(up.resolve()) and got["pin"]["source"] == "https://example.invalid/the-factory.git"
              and str(up.resolve()) in got["says"] and "the-factory.git" in got["says"])
    failed = [n for n, ok in results if not ok]
    for n, ok in results:
        print(("PASS  " if ok else "FAIL  ") + n)
    print(f"selftest: {'PASS' if not failed else 'FAIL'} ({len(results) - len(failed)} of {len(results)})")
    return 0 if not failed else 1
