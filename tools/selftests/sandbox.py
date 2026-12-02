# The self-test of tools/sandbox.py. Not a tool and not a module of its own: `sandbox.py --selftest` runs this file from its source
# text in sandbox.py's own globals. The profiles' text is checked on every machine; the kernel sandbox and the ledger's guard are
# run for real where this machine has one (Landlock on Linux, Seatbelt on macOS), and skipped with a plain note elsewhere.
import shutil  # noqa: E402

PROBE = r'''import errno, json, os, socket, subprocess, sys
out = {}


def attempt(name, fn):
    try:
        fn()
        out[name] = "allowed"
    except PermissionError:
        out[name] = "denied"
    except OSError as e:
        out[name] = f"error {e.errno}"


def net():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    code = s.connect_ex(("127.0.0.1", 9))
    s.close()
    if code in (errno.EPERM, errno.EACCES):
        raise PermissionError(code, "denied")


attempt("write outside", lambda: open(sys.argv[1], "w").close())
attempt("read the tools", lambda: open(sys.argv[2]).read())
attempt("list the tools", lambda: os.listdir(os.path.dirname(sys.argv[2])))
attempt("write its scratch", lambda: open("made-here.txt", "w").write("x"))
attempt("the network", net)
child = subprocess.run([sys.executable, "-I", "-S", "-c", "import sys; open(sys.argv[1], 'w').close()", sys.argv[1]], capture_output=True)
out["a process it starts writes outside"] = "allowed" if child.returncode == 0 else "denied"
print(json.dumps(out))
'''

LEDGER_PROBE = r'''import json, os, sys
ledger, study, repo = sys.argv[1], sys.argv[2], sys.argv[3]
out = {}


def attempt(name, fn):
    try:
        fn()
        out[name] = "allowed"
    except PermissionError:
        out[name] = "denied"
    except OSError as e:
        out[name] = f"error {e.errno}"


attempt("read the ledger", lambda: open(ledger).read())
attempt("write the ledger", lambda: open(ledger, "a").close())
attempt("make a file beside it", lambda: open(os.path.join(os.path.dirname(ledger), "new.jsonl"), "w").close())
attempt("write a study", lambda: open(study, "a").close())
attempt("link the ledger elsewhere", lambda: os.link(ledger, os.path.join(os.path.dirname(study), "linked.jsonl")))
attempt("move the repository", lambda: os.rename(repo, repo + "-moved"))
print(json.dumps(out))
'''


def selftest() -> int:
    results = []

    def check(name, passed):
        results.append((name, bool(passed)))

    def skip(name, why):
        print(f"SKIP  {name}: {why}")

    # ---- on every machine: the profiles' text, for given inputs --------------------------------------------------
    p = seatbelt_profile(["/usr", "/opt/py"], ["/s/work"], ["/m/code"])
    check("the analysis's Seatbelt profile, for given lists, is exactly this text", p == (
        '(version 1)\n(deny default)\n'
        "; Apple's base profile for a process to start at all (dyld, the system libraries, a few system services);\n"
        "; without it the interpreter is killed before its first line (seen on macOS 26, 2026-11-30). It opens no user file.\n"
        '(import "system.sb")\n'
        "; the science factory's sandbox around one script (tools/sandbox.py): what is not allowed here is denied\n"
        '(allow process-fork)\n(allow signal (target same-sandbox))\n(allow process-info* (target same-sandbox))\n'
        '(allow sysctl-read)\n(allow file-read-metadata)\n(allow ipc-posix-sem)\n'
        '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))\n'
        '; read, run and map as code\n(allow file-read* process-exec file-map-executable\n  (subpath "/usr")\n  (subpath "/opt/py")\n)\n'
        '; write as well\n(allow file-read* file-write* process-exec file-map-executable\n  (subpath "/s/work")\n)\n'
        '; list, and read no file of\n(allow file-read-data\n  (literal "/m/code")\n)\n'
        '; no network: nothing above allows it\n'))
    check("the profile denies by default and allows no network unless asked, and then the network and host names only",
          "(deny default)" in p and "network" not in p.replace("no network", "")
          and seatbelt_profile(["/usr"], [], network=True).endswith(
              '; the network, for this run only\n(allow network-outbound)\n(allow system-socket)\n'
              '(allow mach-lookup (global-name "com.apple.dnssd.service"))\n'))
    check("a path is written as an SBPL string (a quote and a backslash escaped), an empty list writes no rule",
          '(subpath "/a \\"b\\" \\\\c")' in seatbelt_profile(['/a "b" \\c'], []) and "write as well\n; list" in seatbelt_profile(["/usr"], []))
    try:
        seatbelt_profile(["/a\nb"], [])
        refused = False
    except Cannot:
        refused = True
    check("a path with a control character is refused, never written into a profile", refused)
    lp = ledger_profile(Path("/sf-no-such-root/repo/acts"))
    check("the ledger's Seatbelt profile allows everything but writing, linking, moving or removing the ledger's folder and the "
          "folders on the way to it, and Apple events and `open`", lp == (
              "(version 1)\n(allow default)\n; the science factory's local harness (tools/sandbox.py): the acts ledger is read, never written\n"
              '(deny file-write* file-link\n  (subpath "/sf-no-such-root/repo/acts")\n  (literal "/sf-no-such-root/repo")\n'
              '  (literal "/sf-no-such-root")\n)\n(deny appleevent-send)\n(deny lsopen)\n'))
    chosen = backend()
    want = LANDLOCK if landlock() else SEATBELT if sys.platform == "darwin" and os.access(SANDBOX_EXEC, os.X_OK) else None
    check(f"the backend is chosen in one place: here `{chosen}` (Landlock on Linux, Seatbelt on macOS, none elsewhere)", chosen == want)
    guard = ledger_guard()
    cmd, why = ledger_command(Path("/sf-no-such-root/acts"), ["true"])
    check("the ledger's guard names the same backend, and its command starts the session under it",
          guard["backend"] == chosen and guard["kernel"] == bool(chosen)
          and (cmd[:3] == [SANDBOX_EXEC, "-p", ledger_profile(Path("/sf-no-such-root/acts"))] if chosen == SEATBELT
               else "--deny-ledger" in cmd if chosen == LANDLOCK else cmd == ["true"] and why == NO_KERNEL_GUARD))

    # ---- where this machine has a kernel sandbox: run it for real ----------------------------------------------------
    if not chosen:
        skip("the kernel sandbox and the ledger's guard, run for real", "this machine has neither Landlock nor Seatbelt "
             f"({sys.platform}); the tools run `scratch-only` here and say so")
    else:
        with tempfile.TemporaryDirectory() as t:
            outside = Path(t).resolve() / "outside"
            outside.mkdir()
            for network in (False, True):
                scratch = make_scratch("sf-sandbox-selftest-")
                try:
                    probe = scratch / "work" / "probe.py"
                    probe.write_text(PROBE)
                    ready = Prepared(["{python}"], probe, scratch, pin={}, untrusted=[], mark=("SF_INSIDE_A_STEP", "sandbox-selftest"))
                    ran = ready.run([str(probe), str(outside / f"written-{network}.txt"), str(TOOLS / "sf.py")], scratch / "work",
                                    never_read=[str(TOOLS)], network=network)
                    try:
                        said = json.loads(ran["out"].strip().splitlines()[-1])
                    except (ValueError, IndexError):
                        said = {}
                        print(f"      the probe said: {ran['out'][-400:]!r} {ran['err'][-400:]!r} {ran['sandbox'].get('why_not')}")
                    if not network:
                        check(f"{chosen}: the sandbox was applied and tried, and the output record says `kernel: {chosen}` and what was tried",
                              ran["confined"] == KERNEL and ran["sandbox"]["kernel"] == chosen and not ran["not_run"]
                              and any(x.startswith("write ") for x in ran["sandbox"]["tried_and_kept_out"]))
                        check(f"{chosen}: a write outside the scratch folder is refused, by the script and by a process it starts",
                              said.get("write outside") == "denied" and said.get("a process it starts writes outside") == "denied"
                              and not any(outside.iterdir()))
                        check(f"{chosen}: the tools' folder cannot be read or listed", said.get("read the tools") == "denied"
                              and said.get("list the tools") == "denied")
                        check(f"{chosen}: the script writes its own scratch folder", said.get("write its scratch") == "allowed")
                        if chosen == SEATBELT:
                            check("seatbelt: the network is refused, and the output record says it was tried", said.get("the network") == "denied"
                                  and any("network" in x for x in ran["sandbox"]["tried_and_kept_out"]) and ran["sandbox"]["network"] == "kept out, and tried"
                                  and ran["sandbox"].get("profile_sha256"))
                        else:
                            skip("the network refused", "Landlock does not mediate the network here; the output record says so: "
                                 + ran["sandbox"]["network"])
                    elif chosen == SEATBELT:
                        check("seatbelt: a run the network is allowed to (the unblinding's fetch) is not refused it, and the output record says so",
                              ran["confined"] == KERNEL and said.get("the network") == "allowed" and ran["sandbox"]["network"] == "allowed for this run")
                finally:
                    shutil.rmtree(scratch, ignore_errors=True)
            # the ledger's guard: the agent's session reads the ledger and cannot write it; outside the session it is written
            repo = Path(t).resolve() / "repo"
            (repo / "acts").mkdir(parents=True)
            (repo / "studies").mkdir()
            ledger = repo / "acts" / "ledger.jsonl"
            ledger.write_text("")
            cmd, why = ledger_command(repo / "acts", [sys.executable, "-I", "-S", "-c", LEDGER_PROBE, str(ledger),
                                                      str(repo / "studies" / "log.jsonl"), str(repo)])
            done = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            try:
                said = json.loads(done.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                said = {}
                print(f"      the session said: {done.stdout[-400:]!r} {done.stderr[-400:]!r}")
            check(f"{chosen}: inside the agent's session the ledger can be read and not written, nor a file made beside it, and a study "
                  "can be written", why is None and said.get("read the ledger") == "allowed" and said.get("write the ledger") == "denied"
                  and said.get("make a file beside it") == "denied" and said.get("write a study") == "allowed")
            check(f"{chosen}: inside the agent's session the ledger cannot be linked elsewhere, nor the repository moved",
                  said.get("link the ledger elsewhere") != "allowed" and said.get("move the repository") != "allowed" and repo.is_dir())
            with ledger.open("a") as f:
                f.write("")
            check(f"{chosen}: outside the agent's session the same ledger is written", True)
    for name, passed in results:
        print(("PASS  " if passed else "FAIL  ") + name)
    good = all(p for _n, p in results)
    print(f"selftest: {'PASS' if good else 'FAIL'} ({sum(p for _n, p in results)} of {len(results)})")
    return 0 if good else 1
