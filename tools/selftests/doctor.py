# The self-test of tools/doctor.py. Not a tool and not a module of its own: `doctor.py --selftest` runs this file from its
# source text in doctor.py's own globals. GitHub's answers are fixtures written in the shapes its REST API documents
# (repos, branch protection, rules for a branch, Pages, workflow runs, CODEOWNERS errors, users, secrets), with placeholder logins.
import shutil
import tempfile

REPO = "example-org/example-studies-a"
GOOD_PROTECTION = {"url": f"https://api.github.com/repos/{REPO}/branches/main/protection",
                   "required_status_checks": {"strict": True, "contexts": ["request-check"], "checks": [{"context": "request-check", "app_id": None}]},
                   "enforce_admins": {"enabled": True}, "allow_force_pushes": {"enabled": False},
                   "required_pull_request_reviews": {"dismiss_stale_reviews": True, "require_code_owner_reviews": True, "required_approving_review_count": 1}}
RULES = [{"type": "pull_request", "ruleset_source_type": "Repository", "ruleset_source": REPO, "ruleset_id": 7,
          "parameters": {"required_approving_review_count": 1, "require_code_owner_review": True, "dismiss_stale_reviews_on_push": True,
                         "require_last_push_approval": False, "required_review_thread_resolution": False}},
         {"type": "non_fast_forward", "ruleset_source_type": "Repository", "ruleset_source": REPO, "ruleset_id": 7}]
NOT_FOUND = {"message": "Not Found", "documentation_url": "https://docs.github.com/rest"}


def answers(**over) -> dict:
    base = {f"/repos/{REPO}": (200, {"full_name": REPO, "allow_merge_commit": True, "allow_squash_merge": False, "allow_rebase_merge": False,
                                     "allow_auto_merge": True}),
            f"/repos/{REPO}/branches/main/protection": (200, GOOD_PROTECTION),
            f"/repos/{REPO}/rules/branches/main": (200, []),
            f"/repos/{REPO}/pages": (200, {"url": f"https://api.github.com/repos/{REPO}/pages", "status": "built", "build_type": "workflow"}),
            f"/repos/{REPO}/actions/workflows/agent-requests.yml/runs?per_page=1": (200, {"total_count": 1, "workflow_runs": [
                {"id": 11, "conclusion": "success", "html_url": f"https://github.com/{REPO}/actions/runs/11"}]}),
            f"/repos/{REPO}/codeowners/errors": (200, {"errors": []}),
            "/users/example-responsible-scientist": (200, {"login": "example-responsible-scientist", "type": "User"}),
            "/users/example-scientist": (200, {"login": "example-scientist", "type": "User"}),
            f"/repos/{REPO}/actions/secrets": (200, {"total_count": 2, "secrets": [{"name": "SF_AGENT_APP_ID", "created_at": "2026-11-01T00:00:00Z"},
                                                                                   {"name": "SF_AGENT_APP_KEY", "created_at": "2026-11-01T00:00:00Z"}]})}
    base.update(over)
    asked = []

    def call(path):
        asked.append(path)
        return base.get(path, (404, NOT_FOUND))
    call.asked = asked
    return call


def a_repository(tmp: Path, repository: str = REPO, owners: str = "@example-responsible-scientist @example-scientist") -> Path:
    repo = tmp / "repo"
    shutil.copytree(HERE.parent / "factory", repo / "factory", ignore=shutil.ignore_patterns("__pycache__"))
    fy = repo / "factory" / "factory.yaml"
    fy.write_text(fy.read_text().replace("repository: example-org/example-studies ", f"repository: {repository} "))
    (repo / ".github" / "workflows").mkdir(parents=True)
    for f in WORKFLOWS:
        (repo / ".github" / "workflows" / f).write_text("name: x\n")
    (repo / ".github" / "CODEOWNERS").write_text("\n".join(f"{p} {owners}" for p in REQUEST_PATHS.values()) + "\n")
    return repo


def selftest() -> int:
    results = []
    ok = lambda name, cond: results.append((name, bool(cond)))  # noqa: E731
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        repo = a_repository(tmp)
        before = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        off = doctor(repo, None)
        said = in_words(off)
        ok("offline it reads the files, and says of every setting on GitHub that it was not checked, and never that all is as needed",
           not [f for f in off if f["state"] == "missing"] and sum(f["state"] == "not checked" for f in off) == 8
           and "as needed. That is every setting" not in said and "no token in the environment" in said)
        good = doctor(repo, answers())
        ok("a repository set up as the factory needs, by branch protection, has nothing missing and nothing unchecked",
           not [f for f in good if f["state"] != "ok"] and in_words(good).rstrip().endswith("it cannot see who the right people are"))
        ok("it wrote nothing in the repository", before == {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()})
        bad = doctor(repo, answers(**{
            f"/repos/{REPO}": (200, {"full_name": REPO, "allow_merge_commit": True, "allow_squash_merge": True, "allow_rebase_merge": True,
                                     "allow_auto_merge": False}),
            f"/repos/{REPO}/branches/main/protection": (404, {"message": "Branch not protected"}),
            f"/repos/{REPO}/rules/branches/main": (200, RULES),
            f"/repos/{REPO}/pages": (404, NOT_FOUND),
            f"/repos/{REPO}/actions/workflows/agent-requests.yml/runs?per_page=1": (200, {"total_count": 1, "workflow_runs": [{"id": 12, "conclusion": "failure"}]}),
            f"/repos/{REPO}/codeowners/errors": (200, {"errors": [{"line": 2, "column": 32, "kind": "Unknown owner", "source": "x",
                                                                   "suggestion": None, "message": "Unknown owner on line 2: make sure @example-scientist exists",
                                                                   "path": ".github/CODEOWNERS"}]}),
            "/users/example-scientist": (404, NOT_FOUND),
            f"/repos/{REPO}/actions/secrets": (403, {"message": "Resource not accessible by integration"})}))
        text = in_words(bad)
        ok("by rulesets, it says exactly what is missing, one line each with where to fix it in a browser: the required check, squash and rebase "
           "merging, Pages, the App's failed run, GitHub's error in CODEOWNERS, an account GitHub does not know; and that it could not list the secrets",
           "MISSING: `main` does not require the status check request-check (rulesets). Fix: Settings > Rules" in text
           and "MISSING: squash merging is allowed" in text and "MISSING: rebase merging is allowed" in text
           and "MISSING: auto-merge is not allowed" in text and "Fix: Settings > General > Pull Requests: tick Allow auto-merge" in text
           and "MISSING: GitHub Pages is off" in text and "Source: GitHub Actions" in text
           and "MISSING: the agent-requests workflow's last run ended failure" in text
           and "MISSING: GitHub finds an error in CODEOWNERS, line 2" in text and "MISSING: CODEOWNERS names @example-scientist, and GitHub has no such account" in text
           and "NOT CHECKED: the secrets" in text and "`main` requires review from code owners (rulesets)" in text
           and all(len(ln.splitlines()) == 1 for ln in text.splitlines()))
        unprotected = doctor(repo, answers(**{f"/repos/{REPO}/branches/main/protection": (404, {"message": "Branch not protected"})}))
        ok("a branch with neither protection nor a ruleset is missing, with the ruleset to make",
           any(f["state"] == "missing" and "has no protection and no ruleset" in f["what"] and "New branch ruleset" in f["fix"] for f in unprotected))
        hidden = doctor(repo, answers(**{f"/repos/{REPO}": (200, {"full_name": REPO}), f"/repos/{REPO}/branches/main/protection": (403, {"message": "x"}),
                                         f"/repos/{REPO}/actions/workflows/agent-requests.yml/runs?per_page=1": (200, {"total_count": 0, "workflow_runs": []})}))
        ok("a token that may not see the merge methods or the protection says so, and with no run of the agent-requests workflow it cannot tell "
           "whether the App opens requests", sum(f["state"] == "not checked" for f in hidden) >= 3
           and any("has not run yet" in f["what"] for f in hidden) and any("merge methods" in f["what"] and f["state"] == "not checked" for f in hidden)
           and any(f["what"].startswith("auto-merge") and f["state"] == "not checked" for f in hidden))
        one = a_repository(tmp / "one", owners="@example-responsible-scientist")
        single = doctor(one, answers(**{f"/repos/{REPO}/actions/workflows/agent-requests.yml/runs?per_page=1": (200, {"total_count": 0, "workflow_runs": []})}))
        ok("where the App is not known to open requests, one account on a request's line is missing: its author could not approve it; "
           "offline it is not checked", any(f["state"] == "missing" and "names one account for the registration" in f["what"] for f in single)
           and any(f["state"] == "not checked" and "names one account for the registration" in f["what"] for f in doctor(one, None))
           and not any("names one account" in f["what"] for f in doctor(one, answers())))
        placeholder = a_repository(tmp / "ph", repository="example-org/example-studies")
        (placeholder / ".github" / "workflows" / "waiting.yml").unlink()
        (placeholder / ".github" / "CODEOWNERS").write_text("studies/*/registration-request/ @THE-RESPONSIBLE-SCIENTIST @THE-SCIENTIST\n")
        ph = in_words(doctor(placeholder, None))
        ok("the shipped placeholder repository, a workflow not copied, a request folder nobody owns and the template's placeholders are each missing",
           "MISSING: factory.yaml names no repository of yours" in ph and "MISSING: the workflow .github/workflows/waiting.yml is not there" in ph
           and "MISSING: CODEOWNERS names nobody for the sign-off" in ph and "placeholders (@THE-...)" in ph)
        lrepo = a_repository(tmp / "local")
        fy = lrepo / "factory" / "factory.yaml"
        fy.write_text(fy.read_text().replace("    harness: github     ", "    harness: local      ", 1))
        (lrepo / "acts").mkdir()
        os.chmod(lrepo / "acts", 0o777)
        lfound = in_words(doctor(lrepo, None))
        kernel = neighbour("sandbox").ledger_guard()["kernel"]
        os.chmod(lrepo / "acts", 0o755)
        (lrepo / ".claude").mkdir()
        (lrepo / ".claude" / "settings.json").write_text(json.dumps(yaml.safe_load((lrepo / "factory" / "harnesses" / "local" / "harness.yaml").read_text())["ledger"]["claude_code_settings"]))
        lgood = doctor(lrepo, None)
        ok("local mode: it asks no platform, says a ledger folder others may write is missing and the settings not rendered, says whether the "
           "kernel backend is here (\"not enforced by the kernel\" where not), and with all set has nothing missing but that",
           "local mode: the acts are made on this machine" in lfound and "may be written by others than you" in lfound
           and "Claude Code settings that deny the agent writes to the ledger are not rendered" in lfound and "workflow" not in lfound
           and [f["what"] for f in lgood if f["state"] != "ok"] == ([] if kernel else [neighbour("sandbox").NO_KERNEL_GUARD, NO_ANALYSIS_SANDBOX]))
        cc = yaml.safe_load((lrepo / "factory" / "harnesses" / "local" / "harness.yaml").read_text())["ledger"]["claude_code_settings"]
        as_rendered = json.loads(json.dumps(cc))
        as_rendered["permissions"]["deny"] = cc["permissions"]["deny"] + ["Bash(uv run tools/sf.py record-registration:*)", "Bash(uv run --no-config tools/sf.py record-registration:*)"]
        (lrepo / ".claude" / "settings.json").write_text(json.dumps(as_rendered, indent=1) + "\n")
        rendered_found = in_words(doctor(lrepo, None))
        weaker = json.loads(json.dumps(as_rendered))
        weaker["sandbox"]["allowUnsandboxedCommands"] = True
        (lrepo / ".claude" / "settings.json").write_text(json.dumps(weaker))
        weaker_found = in_words(doctor(lrepo, None))
        no_deny = json.loads(json.dumps(as_rendered))
        no_deny["permissions"]["deny"] = no_deny["permissions"]["deny"][1:]
        (lrepo / ".claude" / "settings.json").write_text(json.dumps(no_deny))
        no_deny_found = in_words(doctor(lrepo, None))
        ok("local mode: the settings as render.py writes them (the harness's, with the person's commands denied beside them) are rendered; a "
           "sandbox that lets a command out, or a ledger deny rule taken away, is not",
           "ok: the Claude Code settings deny the agent writes to the ledger's folder" in rendered_found
           and "settings that deny the agent writes to the ledger are not rendered" in weaker_found
           and "settings that deny the agent writes to the ledger are not rendered" in no_deny_found)
        ok("local mode: it names the kernel sandbox of analyses and a plan's commands here (Landlock, Seatbelt) or says there is none",
           (f"ok: an analysis and a plan's command run inside the kernel sandbox here: {ANALYSIS_SANDBOXES[neighbour('sandbox').backend()]}" in lfound) if kernel
           else f"MISSING: {NO_ANALYSIS_SANDBOX}" in lfound)
        ok("the token is used for the answers and nothing asks a host other than api.github.com", API == "https://api.github.com"
           and all(p.startswith("/") for p in answers().asked))
    for name, passed in results:
        print(("PASS  " if passed else "FAIL  ") + name)
    good = all(p for _n, p in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(p for _n, p in results)} of {len(results)})")
    return 0 if good else 1
