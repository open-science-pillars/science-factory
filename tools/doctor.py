#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""doctor: is the repository where the studies live set up for the acts by people? Say exactly what is missing.

It reads the repository's own files (factory/factory.yaml, .github/workflows/, .github/CODEOWNERS) and, with a token in
the environment (GH_TOKEN, GITHUB_TOKEN or SF_PLATFORM_TOKEN, read for this run and never written anywhere), asks GitHub
about the settings a clone cannot show:

  the branch       the protected branch's rules, from its branch protection or its rulesets: a pull request before
                   merging, as many approvals as the factory asks, review from code owners, stale approvals
                   dismissed, the required check `request-check`, no force pushes, administrators not exempt
  merge methods    merge commits allowed; squash only where the factory lists it; rebase merging off
  auto-merge       "Allow auto-merge" on, so that approving is the one gesture (agent-requests.workflow.yml turns it on
                   for each request it opens, and GitHub merges once the approval and the required checks are in)
  Pages            on, with the source GitHub Actions (for the report)
  the App          whether the repository's GitHub App opens requests: by the last run of the agent-requests
                   workflow; with no run it says it cannot tell
  CODEOWNERS       present, covering each request's folder, two accounts where the App does not open requests,
                   every login an account GitHub knows, and no error GitHub reports in the file
  secrets          SF_AGENT_APP_ID and SF_AGENT_APP_KEY present, where the token may list secret names (never values)

In local mode (`harness: local`) it asks no platform, and checks instead: the kernel backend that keeps the agent's sandbox from
writing the acts ledger (Landlock on Linux, Seatbelt on macOS; with none it says "the agent's sandbox is not enforced by the
kernel here"), that the ledger's folder is the person's and nobody else may write it, and that the Claude Code settings denying
it are rendered (render.py's, which hold the local harness's settings and deny the person's commands beside them).

Each finding is one line: `ok:`, `MISSING:` with what to do in a browser, or `NOT CHECKED:` with why. Offline, or with a
token that may not see a setting, it says what it could not check; it never says all is well when something went
unchecked. Run it again after changing a setting. It writes nothing, and it makes no act.

Usage:
  doctor.py --repo DIR [--json]
  doctor.py --selftest
"""
import sys

sys.dont_write_bytecode = True
# The clean start, the uv configuration guard and the source-only loader, held once in tools/_start.py and run from its
# source text before anything is imported (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34).
_start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import urllib.error  # noqa: E402
import urllib.request  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
common = neighbour("common")
API = "https://api.github.com"
TOKENS = ("SF_PLATFORM_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
CHECK = "request-check"
WORKFLOWS = {"acts.yml": "acts.workflow.yml", "agent-requests.yml": "agent-requests.workflow.yml", "waiting.yml": "waiting.workflow.yml"}
REQUEST_PATHS = {"the registration": "studies/*/registration-request/", "the sign-off": "studies/*/sign-off-request/",
                 "the retry": "studies/*/retry-request/"}
SECRETS = ("SF_AGENT_APP_ID", "SF_AGENT_APP_KEY")
LOGIN = re.compile(r"@([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))(?:/[A-Za-z0-9_.-]+)?")
PLACEHOLDER_REPOSITORIES = ("example-org/example-studies",)


def ask(path: str, token: str) -> tuple:
    """(status, body) of one GET at api.github.com, with the token in a header and nowhere else."""
    req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                                      "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "science-factory-doctor"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except ValueError:
            return e.code, None
    except (urllib.error.URLError, OSError, ValueError) as e:
        return 0, {"message": f"{type(e).__name__}: {e}"}


def codeowners_lines(text: str) -> list:
    """[(pattern, [owners])] of a CODEOWNERS file, comments and blank lines left out."""
    out = []
    for ln in text.splitlines():
        ln = ln.split("#", 1)[0].strip()
        if ln:
            words = ln.split()
            out.append((words[0], words[1:]))
    return out


def covers(lines: list, path: str) -> list:
    """The owners of the last line whose pattern matches the path, as GitHub takes the last match."""
    import fnmatch
    found = []
    for pattern, owners in lines:
        p = pattern.lstrip("/").rstrip("/")
        if fnmatch.fnmatch(path.rstrip("/"), p) or fnmatch.fnmatch(path.rstrip("/"), p + "/*") or p == "*":
            found = owners
    return found


ANALYSIS_SANDBOXES = {"landlock": "Landlock (Linux), which keeps them to their scratch folder and what they are given to read",
               "seatbelt": "Seatbelt (macOS, through sandbox-exec), which keeps them to their scratch folder and what they are given to "
                           "read, and from the network"}
NO_ANALYSIS_SANDBOX = "an analysis and a plan's command run `scratch-only` here: no kernel sandbox keeps them from what they should not open"


def holds(have, want) -> bool:
    """Whether the settings on disk hold every setting the local harness gives: each value the same, and each list (the deny
    rules) with every entry of it. render.py writes more beside them (the person's commands denied), which is no drift."""
    if isinstance(want, dict):
        return isinstance(have, dict) and all(k in have and holds(have[k], v) for k, v in want.items())
    if isinstance(want, list):
        return isinstance(have, list) and all(x in have for x in want)
    return have == want


def local_mode(repo: Path, spec: dict, say, out: list) -> list:
    """Local mode (factory/harnesses/local/): no platform is asked. The ledger's folder is the person's alone, the kernel backend that
    keeps the agent's sandbox from writing it is here or not, and the Claude Code settings that deny it are rendered."""
    sandbox = neighbour("sandbox")
    try:
        harness = yaml.safe_load((repo / "factory" / "harnesses" / "local" / "harness.yaml").read_text()) or {}
        rel = harness["ledger"]["path"]
    except (OSError, yaml.YAMLError, KeyError, TypeError):
        say("missing", "factory.yaml says `harness: local`, and factory/harnesses/local/harness.yaml names no ledger", "copy the local harness from the science factory")
        return out
    say("ok", "local mode: the acts are made on this machine and kept in " + rel + "; no platform is asked")
    guard = sandbox.ledger_guard()
    if guard["kernel"]:
        say("ok", guard["words"])
    else:
        say("missing", guard["words"], "start the agent's session on a machine with a kernel backend (Landlock on Linux, Seatbelt on macOS); "
            "until then every local standing says so")
    chosen = sandbox.backend()
    if chosen:
        say("ok", f"an analysis and a plan's command run inside the kernel sandbox here: {ANALYSIS_SANDBOXES[chosen]}")
    else:
        say("missing", NO_ANALYSIS_SANDBOX, "run analyses and studies on Linux with Landlock or on macOS; here every output record says `scratch-only`")
    folder = (repo / rel).parent
    if not folder.exists():
        say("ok", f"the ledger's folder {folder.name}/ is not there yet: the first act makes it")
    else:
        st = folder.stat()
        if hasattr(os, "getuid") and st.st_uid != os.getuid():
            say("missing", f"the ledger's folder {folder.name}/ belongs to another account", f"make it yours: chown -R \"$USER\" {folder.name}")
        elif st.st_mode & 0o022:
            say("missing", f"the ledger's folder {folder.name}/ may be written by others than you", f"chmod go-w {folder.name} {rel}")
        else:
            say("ok", f"the ledger's folder {folder.name}/ is yours, and nobody else may write it")
    render = repo / "factory" / "harnesses" / "claude-code" / "render.py"
    want = (harness["ledger"].get("claude_code_settings") or {})
    try:
        have = json.loads((repo / ".claude" / "settings.json").read_text())
    except (OSError, ValueError):
        have = None
    if holds(have, want):
        say("ok", "the Claude Code settings deny the agent writes to the ledger's folder (.claude/settings.json, rendered)")
    else:
        say("missing", "the Claude Code settings that deny the agent writes to the ledger are not rendered (.claude/settings.json)",
            f"uv run {render.relative_to(repo).as_posix()}")
    return out


def doctor(repo: Path, call=None) -> list:
    """The findings, each {"state": ok|missing|not checked, "what", "fix"?}. `call(path)` asks GitHub; None means offline."""
    out = []
    say = lambda state, what, fix=None: out.append({"state": state, "what": what, **({"fix": fix} if fix else {})})  # noqa: E731
    try:
        spec = yaml.safe_load((repo / "factory" / "factory.yaml").read_text()) or {}
    except (OSError, yaml.YAMLError):
        say("missing", "factory/factory.yaml: there is no factory here to check", "copy factory/ and tools/ into this repository by a pull request (docs/CREATE-A-FACTORY.md)")
        return out
    plat = ((spec.get("procedure") or {}).get("platform") or {})
    if plat.get("harness") == "local":
        return local_mode(repo, spec, say, out)
    name, branch = str(plat.get("repository") or ""), str(plat.get("protected_branch") or "main")
    approvals, methods = int(plat.get("approvals") or 1), [str(m) for m in plat.get("merge_methods") or ["merge"]]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}", name) or name in PLACEHOLDER_REPOSITORIES:
        say("missing", f"factory.yaml names no repository of yours under procedure.platform.repository ({name or 'none'})",
            "write owner/name of this repository there, by a pull request")
    else:
        say("ok", f"factory.yaml names the repository {name}, branch {branch}, {approvals} approval(s), merge methods {', '.join(methods)}")
    wf = repo / ".github" / "workflows"
    for f, template in WORKFLOWS.items():
        if (wf / f).is_file():
            say("ok", f"the workflow .github/workflows/{f} is there")
        else:
            say("missing", f"the workflow .github/workflows/{f} is not there", f"copy factory/harnesses/github/{template} to .github/workflows/{f} by a pull request")
    co = next((p for p in (repo / ".github" / "CODEOWNERS", repo / "CODEOWNERS", repo / "docs" / "CODEOWNERS") if p.is_file()), None)
    lines = codeowners_lines(co.read_text()) if co else []
    if not co:
        say("missing", "there is no CODEOWNERS file, so GitHub asks nobody to review a request",
            "copy factory/harnesses/github/CODEOWNERS.template to .github/CODEOWNERS with your logins, by a pull request")
    app_runs = None
    if call is not None and name:
        st, body = call(f"/repos/{name}/actions/workflows/agent-requests.yml/runs?per_page=1")
        runs = (body or {}).get("workflow_runs") if st == 200 and isinstance(body, dict) else None
        app_runs = runs[0] if runs else ([] if runs == [] else None)
    app_ok = isinstance(app_runs, dict) and app_runs.get("conclusion") == "success"
    logins = set()
    told = common.decision_declared(spec).get("route") != "pull-request"  # a decision told to the agent has no request folder to own
    for what, path in REQUEST_PATHS.items():
        if what == "the decision" and told:
            continue
        owners = covers(lines, path.replace("*", "X"))
        if co and not owners:
            say("missing", f"CODEOWNERS names nobody for {what} ({path})", f"add a line `{path} @LOGIN @LOGIN` to .github/CODEOWNERS, by a pull request")
        elif co and len(owners) < 2 and call is None:
            say("not checked", f"CODEOWNERS names one account for {what} ({path}): enough only where the App opens the requests, which "
                "cannot be told offline")
        elif co and len(owners) < 2 and not app_ok:
            say("missing", f"CODEOWNERS names one account for {what} ({path}), and the App is not known to open requests: the author cannot approve their own",
                "name a second account on that line, or set up the App (the agent-requests workflow) so its bot is the author")
        elif co:
            say("ok", f"CODEOWNERS names {', '.join(owners)} for {what}")
        logins |= {m.group(1) for o in owners for m in [LOGIN.fullmatch(o)] if m and "/" not in o}
    if any("THE-" in o for _p, owners in lines for o in owners):
        say("missing", "CODEOWNERS still holds the template's placeholders (@THE-...)", "put the real logins or teams in their place, by a pull request")
    if call is None:
        for what in ("the protected branch's rules (branch protection or rulesets)", "the merge methods", "auto-merge", "GitHub Pages", "whether the App opens requests",
                     "that each CODEOWNERS login is an account", "GitHub's errors in CODEOWNERS", "the secrets SF_AGENT_APP_ID and SF_AGENT_APP_KEY"):
            say("not checked", f"{what}: no token in the environment ({', '.join(TOKENS)}), so GitHub was not asked")
        return out
    if not name:
        return out
    st, r = call(f"/repos/{name}")
    if st != 200 or not isinstance(r, dict):
        say("not checked", f"the repository {name}: GitHub answered {st} ({(r or {}).get('message') if isinstance(r, dict) else ''}); nothing else on GitHub was asked")
        return out
    # merge methods
    seen = {k: r.get(k) for k in ("allow_merge_commit", "allow_squash_merge", "allow_rebase_merge")}
    if None in seen.values():
        say("not checked", "the merge methods: this token is not shown them (they need write access to the repository)")
    else:
        if not seen["allow_merge_commit"] and "merge" in methods:
            say("missing", "merge commits are not allowed", "Settings > General > Pull Requests: tick Allow merge commits")
        if seen["allow_squash_merge"] and "squash" not in methods:
            say("missing", "squash merging is allowed, and the factory does not list it", "Settings > General > Pull Requests: untick Allow squash merging")
        if seen["allow_rebase_merge"]:
            say("missing", "rebase merging is allowed", "Settings > General > Pull Requests: untick Allow rebase merging")
        if seen["allow_merge_commit"] and not seen["allow_rebase_merge"] and (not seen["allow_squash_merge"] or "squash" in methods):
            say("ok", "the merge methods are the ones the factory allows")
    # auto-merge: the person's approval is the one gesture only where GitHub may merge after it
    if r.get("allow_auto_merge") is None:
        say("not checked", "auto-merge: this token is not shown whether the repository allows it (that needs write access to the repository)")
    elif r.get("allow_auto_merge"):
        say("ok", "auto-merge is allowed: GitHub merges each request once the person approves and the required checks pass")
    else:
        say("missing", "auto-merge is not allowed: approving is not the one gesture, and a person has to merge each request after approving it",
            "Settings > General > Pull Requests: tick Allow auto-merge")
    # the branch: classic protection, then rulesets (readable with read access)
    rules = {}
    st, prot = call(f"/repos/{name}/branches/{branch}/protection")
    if st == 200 and isinstance(prot, dict):
        pr = prot.get("required_pull_request_reviews") or {}
        rules = {"pull_request": bool(pr), "approvals": pr.get("required_approving_review_count"), "code_owners": pr.get("require_code_owner_reviews"),
                 "dismiss_stale": pr.get("dismiss_stale_reviews"), "checks": list(((prot.get("required_status_checks") or {}).get("contexts")) or [])
                 + [c.get("context") for c in (prot.get("required_status_checks") or {}).get("checks") or [] if isinstance(c, dict)],
                 "force_pushes": (prot.get("allow_force_pushes") or {}).get("enabled"), "admins": (prot.get("enforce_admins") or {}).get("enabled"),
                 "source": "branch protection"}
    st2, rs = call(f"/repos/{name}/rules/branches/{branch}")
    if st2 == 200 and isinstance(rs, list) and rs:
        for rule in rs:
            p = rule.get("parameters") or {}
            if rule.get("type") == "pull_request":
                rules.update(pull_request=True, approvals=max(int(rules.get("approvals") or 0), int(p.get("required_approving_review_count") or 0)),
                             code_owners=rules.get("code_owners") or p.get("require_code_owner_review"),
                             dismiss_stale=rules.get("dismiss_stale") or p.get("dismiss_stale_reviews_on_push"))
            elif rule.get("type") == "required_status_checks":
                rules["checks"] = list(rules.get("checks") or []) + [c.get("context") for c in p.get("required_status_checks") or [] if isinstance(c, dict)]
            elif rule.get("type") == "non_fast_forward":
                rules["force_pushes"] = False
        rules["source"] = "branch protection and rulesets" if rules.get("source") else "rulesets"
        rules.setdefault("admins", None)
    if not rules:
        if st in (401, 403):
            say("not checked", f"the rules of `{branch}`: this token may not read its branch protection ({st}; it needs read access to "
                "Administration) and GitHub listed no ruleset for it")
        else:
            say("missing", f"the branch `{branch}` has no protection and no ruleset", f"Settings > Rules > Rulesets > New branch ruleset for `{branch}`: "
                f"require a pull request with {approvals} approval(s), review from Code Owners, dismiss stale approvals, the status check {CHECK}, block force pushes")
    else:
        src = rules["source"]
        needs = [("a pull request before merging", rules.get("pull_request"), "Require a pull request before merging"),
                 (f"{approvals} approval(s)", int(rules.get("approvals") or 0) >= approvals, f"Required approvals: {approvals}"),
                 ("review from code owners", rules.get("code_owners"), "Require review from Code Owners"),
                 ("stale approvals dismissed", rules.get("dismiss_stale"), "Dismiss stale pull request approvals when new commits are pushed"),
                 (f"the status check {CHECK}", CHECK in (rules.get("checks") or []), f"Require status checks to pass: add {CHECK}"),
                 ("no force pushes", rules.get("force_pushes") is False, "Block force pushes")]
        for what, good, fix in needs:
            if good:
                say("ok", f"`{branch}` requires {what} ({src})")
            else:
                say("missing", f"`{branch}` does not require {what} ({src})", f"Settings > Rules (or Branches) for `{branch}`: {fix}")
        if rules.get("admins") is False:
            say("missing", f"administrators may bypass the rules of `{branch}`", f"Settings > Branches > `{branch}`: tick Do not allow bypassing the above settings")
        elif rules.get("admins") is None:
            say("not checked", "whether administrators may bypass the rules (rulesets show their bypass list only to administrators)")
    # Pages
    st, pg = call(f"/repos/{name}/pages")
    if st == 404:
        say("missing", "GitHub Pages is off, so the report is not published", "Settings > Pages > Build and deployment > Source: GitHub Actions")
    elif st == 200 and isinstance(pg, dict):
        if pg.get("build_type") == "workflow":
            say("ok", "GitHub Pages is on, with the source GitHub Actions")
        else:
            say("missing", f"GitHub Pages builds from a branch ({pg.get('build_type')})", "Settings > Pages > Build and deployment > Source: GitHub Actions")
    else:
        say("not checked", f"GitHub Pages: GitHub answered {st}")
    # the App, by the agent-requests workflow's last run
    if app_ok:
        say("ok", f"the App opens requests: the agent-requests workflow's last run succeeded ({app_runs.get('html_url') or app_runs.get('id')})")
    elif isinstance(app_runs, dict):
        say("missing", f"the agent-requests workflow's last run ended {app_runs.get('conclusion')}: the App may not be installed, or its secrets are wrong",
            "Settings of the account > Developer settings > GitHub Apps: install the App on this repository; check SF_AGENT_APP_ID and SF_AGENT_APP_KEY")
    elif app_runs == []:
        say("not checked", "whether the App opens requests: the agent-requests workflow has not run yet; push a request to a branch agent/... and run this again")
    else:
        say("not checked", "whether the App opens requests: GitHub did not show the agent-requests workflow's runs")
    # CODEOWNERS on GitHub: its errors, and each login an account
    if co:
        st, errs = call(f"/repos/{name}/codeowners/errors")
        if st == 200 and isinstance(errs, dict):
            for e in (errs.get("errors") or [])[:10]:
                say("missing", f"GitHub finds an error in CODEOWNERS, line {e.get('line')}: {e.get('message') or e.get('kind')}", "correct that line, by a pull request")
            if not errs.get("errors"):
                say("ok", "GitHub finds no error in CODEOWNERS")
        else:
            say("not checked", f"GitHub's errors in CODEOWNERS: it answered {st}")
        for login in sorted(logins):
            if login.startswith("THE-"):
                continue
            st, u = call(f"/users/{login}")
            if st == 404:
                say("missing", f"CODEOWNERS names @{login}, and GitHub has no such account", "correct the login in .github/CODEOWNERS, by a pull request")
            elif st != 200:
                say("not checked", f"whether @{login} is an account: GitHub answered {st}")
    # secrets, by name only
    st, sec = call(f"/repos/{name}/actions/secrets")
    if st == 200 and isinstance(sec, dict):
        have = {s.get("name") for s in sec.get("secrets") or []}
        for s_ in SECRETS:
            if s_ in have:
                say("ok", f"the secret {s_} is set (its value is not read)")
            else:
                say("missing", f"the secret {s_} is not set", f"Settings > Secrets and variables > Actions > New repository secret: {s_}")
    else:
        say("not checked", f"the secrets {', '.join(SECRETS)}: this token may not list secret names ({st}); the App's last run above says whether they work")
    return out


def in_words(found: list) -> str:
    lines = []
    for f in found:
        tag = {"ok": "ok:", "missing": "MISSING:", "not checked": "NOT CHECKED:"}[f["state"]]
        lines.append(f"{tag} {f['what']}" + (f". Fix: {f['fix']}" if f.get("fix") else ""))
    n = {k: sum(1 for f in found if f["state"] == k) for k in ("ok", "missing", "not checked")}
    lines.append(f"doctor: {n['missing']} missing, {n['not checked']} not checked, {n['ok']} as needed"
                 + ("" if n["missing"] or n["not checked"] else ". That is every setting this tool reads; it cannot see who the right people are"))
    return "\n".join(lines) + "\n"


def selftest(*args, **kwargs) -> int:
    """The tool tests itself: tools/selftests/doctor.py, run from its source text in this tool's own globals."""
    return _selftests()["selftest"](*args, **kwargs)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--repo", type=Path, default=Path("."), help="the repository where the studies live (default: .)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    token = next((os.environ[k] for k in TOKENS if str(os.environ.get(k) or "").strip()), None)
    found = doctor(a.repo.resolve(), (lambda path: ask(path, token)) if token else None)
    print(json.dumps(found, indent=1) if a.json else in_words(found), end="" if not a.json else "\n")
    return 1 if any(f["state"] == "missing" for f in found) else 0


if __name__ == "__main__":
    sys.exit(main())
