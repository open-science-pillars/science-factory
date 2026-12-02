#!/usr/bin/env python3
"""sandbox: how the tools of this package run a script they do not trust.

An analysis of the exploring tool, and every command of an analysis plan that the
study tool runs (a test, a dry run step, a fetch, the unblinding's analysis),
is somebody's script. This file is the one way such a script is started
(`Prepared`, then its `run`). It uses the standard library and nothing else,
and the study tool binds it into every registration together with itself.

What a script started here is given.

  A world of its own. The caller makes a scratch folder; the script may write
  there and nowhere else (shared memory apart, which Python's multiprocessing
  needs: see SHARED_MEMORY), and may read the system's folders, one interpreter,
  and the places the caller lists (a plan's own code folders, the files a
  command names). It is never given the tools of this package, the launcher's
  cache, the home folder, or anything the caller did not list.

  An interpreter prepared beforehand, chosen by the tool. `uv run SCRIPT` does
  not run uv inside the sandbox. Before the script starts, and outside the
  sandbox, uv finds the Python the factory pins (factory.yaml, `scripts`)
  among its own installs or the system's; the tool checks it by path (a
  system's folder or uv's own, never one the script's side supplies or
  anybody may write) and by checksum, and the output record records both. Nothing
  the script or its folder says chooses it: a `requires-python` that is not a
  version specifier, or that the pinned Python does not meet, `--python` for
  another version, and a `[tool.uv]` table are refused before uv runs. uv
  then makes a throwaway environment from that interpreter and installs the
  script's own dependencies (PEP 723), each a plain name with versions,
  written by the tool into a requirements file, from wheels only, so that no
  package's build code runs, and from the factory's index only. uv runs
  in an empty folder of the tool's, with its discovery of configuration off
  (`--no-config`) and a configuration file the tool writes, so no uv.toml or
  pyproject.toml of the study, the analysis or any folder above them (or the
  user's) is read, and a setting in the environment that would choose an
  index is refused. The script is then started with that environment's
  interpreter, which it can read and cannot write; no code of the script or
  of its packages runs before the sandbox is up. `{python}` is the interpreter
  the tool itself runs under, read-only.

  An environment built by the tool. A short fixed list of variables, with
  values the tool makes (PATH, HOME, TMPDIR and the cache all point into the
  scratch folder or at the interpreter), plus the names a plan step lists.
  Nothing else of the caller's arrives: no UV_ variable, no certificate or
  proxy setting, no XDG folder, no PYTHON variable.

  A parent that outlives it. The script is the child of a small keeper
  process (this file, started as `sandbox.py --inside`). On Linux the keeper
  adopts whatever the script leaves behind and ends it before it reports;
  the calling tool then looks again, and a run that still has a living
  descendant is a failed run. Every tool of this package refuses to run
  when a keeper, an analysis or a plan's step is anywhere above it.

The kernel sandbox, chosen in one place (`backend`): Landlock on Linux 5.13 or
later, Seatbelt on macOS, none elsewhere. With Landlock the process the
keeper makes for the script confines itself, before any of the script runs,
to exactly the lists above and its own entry in /proc. With Seatbelt that
process starts, through /usr/bin/sandbox-exec, a second stage of this file
under a profile the tool wrote from the same lists (`seatbelt_profile`),
which denies everything it does not allow, the network included. Either way
nothing the script does afterwards can widen the sandbox, and the processes it
starts inherit it. Then it tries: it must fail to read a file the tool put
outside for the purpose and every path the caller names as never to be
read, and must fail to write beside the scratch folder, into the tool's own
environment and into the tools' folder (with Seatbelt, also to reach the
network, unless the caller allowed it). Only then is the script started, and
the report of that trial is what the output record records: `kernel` (landlock or
seatbelt), with what was tried. On a machine that has a kernel sandbox, one that
cannot be applied or does not hold is a refusal, never a quiet fall-back.

Where there is none (`scratch-only`: Windows, an old Linux kernel) nothing
above is enforced except the scratch folder, the built environment and the
process group. A script there can open and write any path its user can, the
tools and their environments included. The tool compares its own
environment and the tools' folder before and after such a run and says so
when they changed; that is a tripwire a script can step over, not a wall.
docs/WHAT-IS-ENFORCED.md lists which is which.

What the kernel sandbox does not do, anywhere: stop a script reading what is
kept in the system's folders (/etc, /usr, /System); stop it learning whether
a path exists and its size and times. Landlock does not stop the network, nor
a script asking a service that listens on a socket file to act for it; where
the kernel offers it (Landlock 6), abstract sockets and signals to processes
outside the sandbox are closed. Seatbelt denies the network and every socket
file, and every system service but one (the directory service that names
users and groups); `seatbelt_profile` says what it allows and why.
"""
import sys

sys.dont_write_bytecode = True

import contextlib  # noqa: E402
import ctypes  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

THIS = Path(__file__).resolve()
NO_BYTECODE = "/dev/null/sf-no-bytecode" if os.name == "posix" else os.path.join(tempfile.gettempdir(), "sf-no-bytecode")  # a cache prefix that cannot exist: no bytecode is read
TOOLS = THIS.parent

KERNEL = "kernel"             # a kernel sandbox was applied and tried: the script could open what the output record lists, nothing else
SCRATCH_ONLY = "scratch-only"  # no kernel sandbox on this machine: a scratch folder and a built environment, and no more
LANDLOCK, SEATBELT = "landlock", "seatbelt"  # the kernel sandboxes this file can put up; `backend()` chooses
SANDBOX_EXEC = "/usr/bin/sandbox-exec"       # macOS's own launcher of a Seatbelt profile
MARKS = ("SF_INSIDE_AN_ANALYSIS", "SF_INSIDE_A_STEP")  # what the tools put in the environment of a script they run
# a process above this one that is one of these is a script's keeper or the tool that runs one
STARTERS = {"explore.py": ("run", "recheck"), "sf.py": ("test", "dry-run", "unblind"), "sandbox.py": ("--inside",)}
SYSTEM_FOLDERS = ("/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/libx32", "/etc", "/nix", "/sys/devices/system/cpu", "/sys/fs/cgroup",
                  "/proc/cpuinfo", "/proc/meminfo", "/proc/stat", "/proc/filesystems", "/proc/sys/kernel", "/proc/sys/vm",
                  "/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", "/dev/tty", "/run/systemd/resolve")
WRITABLE_DEVICES = ("/dev/null", "/dev/zero", "/dev/tty")
# Shared memory. Python's multiprocessing makes its locks there, so a script that uses several processes needs it.
# It is the one place a sandboxed script can write that outlives it and that another script can read: the output record
# lists whatever the user's own processes left there while the script ran. Nothing the tools run or import is there.
SHARED_MEMORY = "/dev/shm"
# What the kernel sandbox does not keep from a script, said in every output record (A5-06). Landlock decides who may open a file, list a
# folder or write; it does not decide who may ask whether a path exists, what size it has, when it changed, or where a link
# points (stat, access, readlink), and an unprivileged process cannot hide a path from itself without a mount namespace, which
# this sandbox does not make. So a script can learn the size and times of a file it knows the path of, a held-out file included.
# DuckDB locked down (A6-07). The settings a start-up hook puts on DuckDB in the script's own process (no extension, no file outside the
# scratch folder, the configuration fixed) are a guard against a careless script only: a script can take the hook off before it
# imports DuckDB (by removing it from sys.meta_path, or by importing the compiled module afresh), and no setting put on from inside
# the same process can be one the script cannot take off. What confines DuckDB whatever its settings is what confines the
# script: the kernel sandbox, which no code in the process can widen, keeps every file outside the lists from it; nothing keeps the
# network from it, as nothing keeps the network from Python itself. Said in every output record.
DUCKDB_LOCK = ("DuckDB's settings are fixed by a start-up hook in the script's own process, which the script can take off (from "
               "sys.meta_path, or by importing the compiled module afresh); what keeps files from DuckDB is the kernel sandbox, as for any "
               "code in the script, and nothing keeps the network from it")
NOT_KEPT_FROM = ("whether a path exists, its size, its times and where a link points, for any path the script can name, a held-out "
                 "file included (Landlock does not mediate stat, access or readlink); the network; the system's folders; shared memory")
NOT_KEPT_FROM_SEATBELT = ("whether a path exists, its size, its times and where a link points, for any path the script can name, a held-out "
                          "file included (the profile allows file-read-metadata everywhere, as Python needs to start); the system's folders "
                          "(/System, /usr, /private/etc and the time zones); the values of sysctl; the names of users and groups (the one "
                          "system service the profile lets it ask); POSIX semaphores")
LOCALE = re.compile(r"^[A-Za-z0-9_.@-]{1,64}$")
ZONE = re.compile(r"^[A-Za-z][A-Za-z0-9_+-]*(/[A-Za-z0-9_+-]+){0,3}$")
BLOCK = re.compile(r"(?m)^# /// (?P<type>[a-zA-Z0-9-]+)$\s(?P<content>(^#(| .*)$\s)+)^# ///$")  # PEP 723, as the PEP gives it
# what uv is given when it prepares an interpreter, outside the sandbox: where its cache and its Pythons are, how it
# reaches an index, and nothing that names a file of settings or code to load (UV_ENV_FILE, UV_PYTHON, a project).
# UV_NO_CONFIG and UV_PYTHON_DOWNLOADS are set by the tool itself, whatever the caller's are.
# UV_PYTHON_INSTALL_DIR is not passed (A6-15): it would make any folder uv's "own" folder of Pythons, which the path check trusts,
# and the checksum the output record records is the executable's alone, not its standard library's. uv's own folder is its default.
# A7-08: no setting that chooses the Python (UV_PYTHON_PREFERENCE, UV_MANAGED_PYTHON, UV_NO_MANAGED_PYTHON) is passed either: no
# name here is one tools/_start.py counts as choosing packages, an index, the Python or a project (the study tool's self-test
# holds the two lists to each other), and uv is given nothing of the caller's but these names and FOR_UV.
UV_PASSED = ("UV_CACHE_DIR", "UV_NATIVE_TLS", "UV_SYSTEM_CERTS", "UV_OFFLINE",
             "UV_PYTHON_DOWNLOADS", "UV_LINK_MODE", "UV_HTTP_TIMEOUT",
             "UV_CONCURRENT_DOWNLOADS", "UV_NO_PROGRESS", "UV_NO_CONFIG")
UV_DECIDES = ("UV_INDEX", "UV_DEFAULT_INDEX", "UV_INDEX_URL", "UV_EXTRA_INDEX_URL", "UV_FIND_LINKS", "UV_EXCLUDE_NEWER",
              "UV_CONFIG_FILE", "UV_INDEX_STRATEGY", "UV_PRERELEASE", "UV_RESOLUTION")  # these decide what is installed: refused when set
FOR_UV = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "TMPDIR", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME",
          "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY",
          "http_proxy", "https_proxy", "no_proxy", "all_proxy")


class Cannot(Exception):
    """A script could not be started the way this file starts one. The words say why."""


# ---- where this process itself comes from -----------------------------------
def own_environment() -> Path:
    """The environment the running tool's packages are installed in: the folder above its interpreter's when that is
    a virtual environment (as under `uv run`), otherwise the interpreter's own prefix."""
    exe = Path(os.path.abspath(sys.executable))
    return exe.parent.parent if (exe.parent.parent / "pyvenv.cfg").is_file() else Path(sys.prefix)


def interpreter_places(python: str) -> list:
    """What must be readable for an interpreter to start: its environment, and the installation that environment
    was made from (pyvenv.cfg says where; the link that is its `python` says so too)."""
    exe = Path(os.path.abspath(python))
    out = [str(exe.parent.parent)]
    cfg = exe.parent.parent / "pyvenv.cfg"
    if cfg.is_file():
        for line in cfg.read_text(errors="replace").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "home" and value.strip():
                out.append(str(Path(value.strip()).parent))
    real = Path(os.path.realpath(python))
    out += [str(real.parent.parent), sys.base_prefix]
    return [q for q in dict.fromkeys(out) if q not in ("/", "") and os.path.isdir(q)]


def snapshot() -> dict:
    """What the tools run from, as it stands: every file of this tool's own environment and of the tools' folder by
    size and time, and, when that environment sits among others in a launcher's cache, the start-up files of each of
    its neighbours (the other tools' environments are there). Compared before and after a script that ran without
    the kernel sandbox."""
    out = {}

    def walk(root: Path, label: str, only=None):
        for base, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                if only and not only(name):
                    continue
                p = Path(base) / name
                with contextlib.suppress(OSError):
                    st = p.lstat()
                    out[f"{label}/{p.relative_to(root).as_posix()}"] = (st.st_size, st.st_mtime_ns)
    env = own_environment()
    walk(env, "the tool's own environment")
    walk(TOOLS, "tools")
    if env.parent.name.startswith("environments-"):
        starts = lambda n: n.endswith(".pth") or n in ("sitecustomize.py", "usercustomize.py")  # noqa: E731
        with contextlib.suppress(OSError):
            for other in sorted(env.parent.iterdir()):
                if other != env and other.is_dir():
                    for sp in sorted(other.glob("lib/python*/site-packages")):
                        out[f"a neighbouring environment/{other.name}"] = tuple(sorted(os.listdir(sp)))
                        walk(sp, f"a neighbouring environment/{other.name}", starts)
    return out


def changed_since(before: dict) -> list:
    after = snapshot()
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


# ---- who started this process --------------------------------------------------
def _process(pid: int) -> tuple:
    """(the words of a process's command, its parent), from /proc, or from ps where there is none."""
    try:
        words = [w.decode(errors="replace") for w in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")]
        parent = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
        return words, parent
    except (OSError, ValueError, IndexError):
        out = subprocess.run(["ps", "-o", "ppid=,args=", "-p", str(pid)], capture_output=True, text=True,
                             stdin=subprocess.DEVNULL).stdout.split()
        return out[1:], int(out[0])


def started_under(environ=None) -> str | None:
    """What says this process was started by a script the tools ran (an analysis, or a command of a plan), or None.
    Two signs are read. The tools mark the environment of every script they run, which a script can take off. It
    cannot take off its ancestry: every process above this one is read, and one that is a script's keeper
    (`sandbox.py --inside`), `explore.py run` or `recheck`, or `sf.py test`, `dry-run` or `unblind`, says so.
    The interpreter's own options may stand anywhere before the tool's name, with or without a value."""
    environ = os.environ if environ is None else environ
    for mark in MARKS:
        if environ.get(mark):
            return f"the environment says so ({mark})"
    pid = os.getppid()
    base = lambda w: w.replace("\\", "/").rpartition("/")[2]  # noqa: E731
    for _ in range(64):
        if pid <= 1:
            return None
        try:
            words, parent = _process(pid)
        except (OSError, ValueError, IndexError):
            return None
        if words and base(words[0]).lower().startswith(("python", "pypy")):
            for i, w in enumerate(words[1:], 1):
                if i > 1 and words[i - 1] in ("-X", "-W", "--check-hash-based-pycs"):
                    continue  # the value of an interpreter option (`-X pycache_prefix=/a/path`), never the program
                if base(w) in STARTERS:
                    if i + 1 < len(words) and words[i + 1] in STARTERS[base(w)]:
                        return f"process {pid} above this one is `{base(w)} {words[i + 1]}`"
                    break  # the first file named is the program; what follows are its own words
                if not w.startswith("-") and (w.endswith(".py") or "/" in w):
                    break
        pid = parent
    return None


# ---- DuckDB inside an analysis or a plan's step ----------------------------------------------
# A script the tools run may use DuckDB. Started by the interpreter the tools prepare (or `{python}`), it finds this file
# first on its path, as `sitecustomize`, before any of its own code runs: every DuckDB connection it makes, and the
# default one, gets extension autoloading and autoinstalling off, community and unsigned extensions off, no file outside
# its scratch folder (so no remote file: `enable_external_access` off, the scratch folder allowed by name), and a configuration
# fixed with DuckDB's lock_configuration, that nothing it runs afterwards can change. What this cannot stop: a script that starts another Python with
# `-I` or `-S`, or brings its own build of DuckDB, or reaches the network some other way (docs/WHAT-IS-ENFORCED.md).
GUARD_FOLDER = "sf-guard"
DUCKDB_GUARD = '''"""Put here by the science factory's sandbox (tools/sandbox.py): DuckDB in an analysis or a plan's step runs locked down."""
import importlib.abc
import importlib.machinery
import os
import sys

_ALLOWED = [p for p in os.environ.get("SF_DUCKDB_ALLOWED", "").split(os.pathsep) if p]
_OFF = ("autoload_known_extensions", "autoinstall_known_extensions", "allow_community_extensions", "allow_unsigned_extensions")


def _text(s):
    return "'" + str(s).replace("'", "''") + "'"


def _registration(con):
    for k in _OFF:
        con.execute(f"SET {k} = false")
    if _ALLOWED:
        con.execute("SET allowed_directories = [" + ", ".join(_text(p.rstrip("/") + "/") for p in _ALLOWED) + "]")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


def _registered(con):
    try:
        return bool(con.execute("SELECT current_setting('lock_configuration')").fetchall()[0][0])
    except Exception:  # noqa: BLE001
        return False


def _guard(*mods):
    real = mods[0].connect
    if getattr(real, "_sf_guarded", False):  # already the guard's: `duckdb` takes `connect` from `_duckdb`, which was guarded first
        connect = real
    else:
        def connect(*args, **kwargs):
            config = dict(kwargs.pop("config", None) or {})
            for k in ("enable_external_access", "lock_configuration", "allowed_directories", "allowed_paths"):
                config.pop(k, None)
            config.update({k: False for k in _OFF})
            con = real(*args, config=config, **kwargs)
            return con if _registered(con) else _registration(con)
        connect._sf_guarded = True
    for m in mods:
        m.connect = connect
    default = mods[0].default_connection()
    if not _registered(default):
        _registration(default)


_NAMES = ("duckdb", "_duckdb")  # the package and its compiled module: either may be imported first (A5-03)


class _Loader(importlib.abc.Loader):
    def __init__(self, inner):
        self.inner = inner

    def create_module(self, spec):
        return self.inner.create_module(spec)

    def exec_module(self, module):
        self.inner.exec_module(module)
        _guard(*[m for m in (sys.modules.get("_duckdb"), module) if m is not None and hasattr(m, "connect")])


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name not in _NAMES:
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is not None and spec.loader is not None:
            spec.loader = _Loader(spec.loader)
        return spec


sys.meta_path.insert(0, _Finder())
'''


def guard_folder(scratch: Path) -> Path:
    return Path(scratch) / "private" / GUARD_FOLDER


# ---- the environment a script is given --------------------------------------------
# Names the operating system itself adds to every process it starts, whatever environment it was given: on macOS,
# CoreFoundation's __CF_USER_TEXT_ENCODING (the user's id and text encoding, seen on macOS 26 in CI, 2026-11-30). A script
# sees it though nobody passed it; it carries no secret and no choice of code.
OS_ADDED_NAMES = ("__CF_USER_TEXT_ENCODING",) if sys.platform == "darwin" else ()


def minimal_environment(scratch: Path, python: str, passes: dict | None = None, mark: tuple = ("SF_INSIDE_A_STEP", "1")) -> dict:
    """The whole environment of a script the tools run. Built here, never the caller's: a PATH of the interpreter's
    folder and the system's, a home, a temporary folder and a bytecode cache inside the scratch folder, the
    caller's language and time zone when they are plain names, and the variables a plan step lists by name."""
    env = {"PATH": os.pathsep.join(dict.fromkeys([str(Path(python).parent), "/usr/local/bin", "/usr/bin", "/bin"])),
           "HOME": str(scratch / "home"), "TMPDIR": str(scratch / "tmp"), "LANG": "C.UTF-8",
           "PYTHONPYCACHEPREFIX": str(scratch / "cache"), "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONPATH": str(guard_folder(scratch)),  # the DuckDB guard (sitecustomize.py), written by make_scratch
           "SF_DUCKDB_ALLOWED": os.pathsep.join(str(scratch / sub) for sub in ("work", "tmp"))}
    for name in ("LANG", "LC_ALL", "LC_CTYPE"):
        if LOCALE.match(os.environ.get(name, "")):
            env[name] = os.environ[name]
    if ZONE.match(os.environ.get("TZ", "")):
        env["TZ"] = os.environ["TZ"]
    env.update(passes or {})
    env[mark[0]] = mark[1]
    return env


# ---- an interpreter prepared before the script starts ----------------------------------
# Everything that runs before the sandbox is chosen here, never by the script or the folder it sits in: which interpreter
# (the version the factory pins, found by uv among its own installs or the system's, and checked by path and checksum),
# where packages come from (the factory's index, named in a configuration file this tool writes; uv reads no other),
# and which packages (the script's own `dependencies`, each a plain name with versions, written into a requirements file
# this tool writes). A header field that would choose an executable, an index or a source is refused (A5-01, A5-05).
PIN = {"python": "3.13", "package_index": "https://pypi.org/simple",
       "from": "the tool's own default: the factory pins none (factory.yaml, `scripts`)"}
HEADER_KEYS = ("requires-python", "dependencies", "tool")
SPECIFIER = re.compile(r"^\s*(~=|===|==|!=|<=|>=|<|>)\s*(\d+(?:\.\d+)*)(\.\*)?\s*$")
REQUIREMENT = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?(?:\[[A-Za-z0-9._,\s-]*\])?"
                         r"(?:\s*\(?\s*(?:~=|===|==|!=|<=|>=|<|>)\s*[A-Za-z0-9.*+!_-]+(?:\s*,\s*(?:~=|===|==|!=|<=|>=|<|>)\s*[A-Za-z0-9.*+!_-]+)*\s*\)?)?"
                         r"(?:\s*;\s*[A-Za-z0-9_.\s'\"<>=!~(),-]+)?$")
TRUSTED_PLACES = ("/usr", "/bin", "/lib", "/lib64", "/opt", "/nix")  # where a system's interpreter lives; uv's own folder of Pythons is added


def inline_metadata(text: str) -> dict | None:
    """The script's own `# /// script` block (PEP 723), read, or None when it has none."""
    import tomllib
    found = [m for m in BLOCK.finditer(text) if m.group("type") == "script"]
    if len(found) != 1:
        return None
    body = "".join(line[2:] if line.startswith("# ") else line[1:] for line in found[0].group("content").splitlines(keepends=True))
    try:
        return tomllib.loads(body)
    except tomllib.TOMLDecodeError:
        return None


def has_header(text: str) -> bool:
    return bool(re.search(r"(?m)^# /// script\s*$", text))


def _version(text: str) -> tuple:
    return tuple(int(p) for p in text.split("."))


def specifier_allows(spec: str, version: str) -> bool | None:
    """Does a `requires-python` value allow this interpreter's version (such as 3.13.5)? None when the value is not a list of
    version specifiers (PEP 440, as `>=3.11` or `>=3.11,<4`): a path, a program's name or anything else is never read as one."""
    have = _version(version)
    clauses = [c for c in str(spec).split(",")]
    if not clauses or len(str(spec)) > 200:
        return None
    good = True
    for c in clauses:
        m = SPECIFIER.match(c)
        if not m:
            return None
        op, want, star = m.group(1), _version(m.group(2)), bool(m.group(3))
        if star and op not in ("==", "!="):
            return None
        if op == "~=" and len(want) < 2:
            return None
        n = max(len(want), len(have))
        h, w = have + (0,) * (n - len(have)), want + (0,) * (n - len(want))
        if star:
            same = have[:len(want)] + (0,) * max(0, len(want) - len(have)) == want
            good &= same if op == "==" else not same
        elif op in ("==", "==="):
            good &= h == w
        elif op == "!=":
            good &= h != w
        elif op == ">=":
            good &= h >= w
        elif op == "<=":
            good &= h <= w
        elif op == ">":
            good &= h > w
        elif op == "<":
            good &= h < w
        else:  # ~=
            good &= h >= w and have[:len(want) - 1] == want[:len(want) - 1]
    return good


def header_problems(meta: dict | None, text: str) -> list:
    """Why a script's inline header cannot be taken as it is: it chooses something the tool chooses (an interpreter, an
    index, a source of packages, a setting of uv), or it cannot be read. The tool reads `requires-python` only as a check
    on the interpreter it prepares, and `dependencies` only as names with versions."""
    if meta is None:
        return ["the script's `# /// script` block cannot be read (TOML, PEP 723)"] if has_header(text) else []
    p = []
    for k in meta:
        if k not in HEADER_KEYS:
            p.append(f"the script's header has `{k}`, which is not a field of PEP 723 (only requires-python, dependencies and tool)")
    tool = meta.get("tool")
    if tool is not None and (not isinstance(tool, dict) or "uv" in tool):
        p.append("the script's header has a `[tool.uv]` table: what uv does before a script starts (its interpreter, its index, where "
                 "packages come from, its settings) is the tool's to choose, from the factory, never the script's")
    rp = meta.get("requires-python")
    if rp is not None and (not isinstance(rp, str) or specifier_allows(rp, "3.13.0") is None):
        p.append(f"the script's `requires-python = {rp!r}` is not a list of version specifiers (such as \">=3.11\"): a path or the name "
                 "of a program is never taken, because the interpreter is the tool's to choose")
    deps = meta.get("dependencies")
    if deps is not None and not (isinstance(deps, list) and all(isinstance(d, str) for d in deps)):
        p.append("the script's `dependencies` is not a list of requirements")
    for d in deps if isinstance(deps, list) else []:
        if isinstance(d, str) and (not REQUIREMENT.match(d.strip()) or "\n" in d or "@" in d or "://" in d):
            p.append(f"the dependency `{d[:120]}` is not a package name with versions (a direct address, a path, a file, an option "
                     "or a source of its own is refused: packages come from the factory's index only)")
    return p


def _uv_env(base: dict, config: Path | None) -> dict:
    env = {**base, "UV_NO_CONFIG": "1", "UV_PYTHON_DOWNLOADS": "never", "UV_NO_PROGRESS": "1"}
    if config is not None:
        env["UV_CONFIG_FILE"] = str(config)  # the file this tool wrote; with --no-config uv discovers no other
    return env


def uv_environment() -> tuple:
    """(the environment uv is run under when it prepares an interpreter, the settings of the caller's that would decide
    what gets installed). uv runs outside the sandbox and runs none of the script; it is given a short list, never a
    setting that chooses an index, a configuration file, a mirror of Pythons or an interpreter."""
    names = [n for n in (*FOR_UV, *UV_PASSED) if os.environ.get(n) and n not in ("UV_PYTHON_DOWNLOADS", "UV_NO_CONFIG")]
    env = {n: os.environ[n] for n in names}
    if env.get("PATH"):  # a virtual environment's folder on the PATH (the tool's own, under `uv run`) is not where an interpreter is found
        env["PATH"] = os.pathsep.join(q for q in env["PATH"].split(os.pathsep) if q and not (Path(q).parent / "pyvenv.cfg").is_file())
    return env, {n: os.environ[n] for n in UV_DECIDES if os.environ.get(n)}


def interpreter_record(path: str) -> dict:
    real = os.path.realpath(path)
    return {"path": str(path), "real": real, "sha256": sha256(Path(real)), "bytes": os.path.getsize(real) if os.path.isfile(real) else None}


def interpreter_place_problem(real: str, untrusted: list, uv_pythons: str | None) -> str | None:
    """Why an interpreter found for a script is not one the tool takes: it lies where the analysis, the study or their
    scratch folder can write, where anybody may write, or outside the system's folders and uv's own folder of Pythons."""
    rp = Path(real)
    if not rp.is_file() or not os.access(real, os.X_OK):
        return f"{real} is not an executable file"
    for u in untrusted:
        with contextlib.suppress(OSError, ValueError):
            if rp.is_relative_to(Path(os.path.realpath(u))):
                return f"{real} lies inside {u}, which the script's side supplies"
    roots = [Path(os.path.realpath(r)) for r in (*TRUSTED_PLACES, uv_pythons, sys.base_prefix) if r]
    if not any(rp.is_relative_to(r) for r in roots):
        return f"{real} is neither a system's interpreter nor one of uv's own installs (" + ", ".join(map(str, roots)) + ")"
    for q in (rp, rp.parent):
        st = q.stat()
        if st.st_mode & 0o002 and not (q.is_dir() and st.st_mode & 0o1000):
            return f"{q} may be written by anybody on this machine"
    return None


def prepare_interpreter(launcher_words: list, script: Path, private: Path, cwd: Path | None = None, pin: dict | None = None,
                        untrusted: list = ()) -> dict:
    """The interpreter a script will be started with, made ready outside the sandbox: {python, read, how, settings, interpreter}.
    `{python}` (or the tool's own interpreter by its path) is the interpreter this tool runs under. `uv run` gets a new
    environment in `private` (a folder the script cannot write), made from the interpreter the factory pins (`pin`:
    {python, package_index}), which uv finds among its own installs or the system's, never one the script, its header or its
    folder names; then the script's own dependencies, as a requirements file this tool writes, from wheels only and from
    the factory's index only. uv is run in an empty folder of its own with its discovery of configuration off
    (`--no-config`) and a configuration this tool writes, so no uv.toml or pyproject.toml of the study, the analysis or any
    folder above them is read. Nothing of the script and no package code runs here. `cwd` is not used (it was uv's
    working folder; now uv never runs in the study). `untrusted`: folders the script's side supplies, where an
    interpreter is never taken from."""
    first = launcher_words[0] if launcher_words else ""
    if first in ("{python}", sys.executable):
        return {"python": sys.executable, "read": interpreter_places(sys.executable), "settings": {},
                "interpreter": {**interpreter_record(sys.executable), "chosen_by": "the tool: the interpreter it runs under itself"},
                "how": "the interpreter the tool itself runs under, which the script can read and cannot write"}
    pin = {**PIN, **(pin or {})}
    uv = shutil.which("uv")
    if not uv:
        raise Cannot("`uv` is not on the PATH, so the interpreter for `uv run` could not be prepared")
    flags, version, i = launcher_words[2:], None, 0
    while i < len(flags):
        if flags[i] in ("--python", "-p") and i + 1 < len(flags):
            version, i = flags[i + 1], i + 1
        elif flags[i].startswith(("--python=", "-p=")):
            version = flags[i].split("=", 1)[1]
        i += 1
    try:
        text = script.read_text(errors="replace")
    except OSError:
        text = ""
    meta = inline_metadata(text)
    problems = header_problems(meta, text)
    if problems:
        raise Cannot("the script's header chooses what the tool chooses, so nothing was prepared or run: " + "; ".join(problems[:3]))
    meta = meta or {}
    env, decides = uv_environment()
    if decides:
        raise Cannot("this machine's environment sets " + ", ".join(sorted(decides)) + ", which would decide where a script's packages "
                     f"come from; they come from the factory's index ({pin['package_index']}) and from nowhere else, so nothing was "
                     "prepared. Unset it, or change the factory's `scripts.package_index`, which a registration then binds")
    untrusted = [str(q) for q in (*untrusted, script.parent, private.parent) if q]
    if cwd is not None:
        untrusted.append(str(cwd))
    home = private / "uv"
    home.mkdir(parents=True, exist_ok=True)
    config = home / "uv.toml"  # the only configuration uv reads here: written by this tool from the factory
    index = str(pin["package_index"])
    config.write_text(f'index-url = "{index}"\nno-build = true\npython-downloads = "never"\n')
    venv = private / "env"

    def run(*words, downloads: bool = False) -> str:
        e = _uv_env(env, config)
        if downloads:  # uv fetches the pinned Python from its own default source only when no install of it is found
            e.pop("UV_PYTHON_DOWNLOADS", None)
            e["UV_PYTHON_DOWNLOADS"] = os.environ.get("UV_PYTHON_DOWNLOADS") or "automatic"
            e.pop("UV_CONFIG_FILE", None)
        try:
            done = subprocess.run([uv, *words], cwd=str(home), env=e, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        except OSError as err:
            raise Cannot(f"uv could not be run to prepare the interpreter ({err})")
        if done.returncode != 0:
            said = [ln for ln in (done.stderr or done.stdout).strip().splitlines() if not ln.startswith("warning: ")]
            raise Cannot("uv could not prepare the script's interpreter (" + " ".join(words[:2]) + "): " + " | ".join(said[-4:])[:600])
        return done.stdout.strip()
    offline = ["--offline"] if "--offline" in flags else []
    try:
        found = run("python", "find", "--no-config", "--no-project", str(pin["python"]))
    except Cannot:
        if offline:
            raise
        run("python", "install", "--no-config", str(pin["python"]), downloads=True)
        found = run("python", "find", "--no-config", "--no-project", str(pin["python"]))
    found = found.splitlines()[-1].strip() if found else ""
    shown = ""
    with contextlib.suppress(Cannot):  # the version as uv reads it (a venv of uv's own Python may say only 3.13 in its pyvenv.cfg)
        shown = (run("python", "find", "--no-config", "--no-project", "--show-version", str(pin["python"])).splitlines() or [""])[-1].strip()
    uv_pythons = None
    with contextlib.suppress(Cannot):
        uv_pythons = run("python", "dir", "--no-config") or None
    rec = interpreter_record(found)
    why = interpreter_place_problem(rec["real"], untrusted, uv_pythons) if found else "uv found none"
    if why:
        raise Cannot(f"the interpreter found for Python {pin['python']} is not one the tool takes ({why}); nothing was prepared or run")
    run("venv", "--no-config", "--quiet", "--no-project", "--python", rec["real"], *offline, str(venv))
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    have = ""
    with contextlib.suppress(OSError):
        for line in (venv / "pyvenv.cfg").read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() in ("version_info", "version"):
                have = have or v.strip()
    have = re.match(r"\d+(\.\d+)*", have).group(0) if re.match(r"\d+(\.\d+)*", have) else ""
    if re.fullmatch(r"\d+(\.\d+)+", shown) and (not have or shown.split(".")[:len(have.split("."))] == have.split(".")):
        have = shown
    if os.path.realpath(python) != rec["real"] or interpreter_record(str(python))["sha256"] != rec["sha256"] or not have:
        raise Cannot("the environment uv made does not run the interpreter the tool chose (by path and checksum); nothing was run")
    if have.split(".")[:len(str(pin["python"]).split("."))] != str(pin["python"]).split("."):
        raise Cannot(f"uv found Python {have} for the pinned {pin['python']}; nothing was run")
    rp = meta.get("requires-python")
    if rp and not specifier_allows(rp, have):
        raise Cannot(f"the script asks for Python {rp}, and the factory pins Python {pin['python']} (here {have}): the interpreter "
                     "is the factory's, so the script is not run")
    if version is not None and not (re.fullmatch(r"\d+(\.\d+){0,2}", version) and have.split(".")[:len(version.split("."))] == version.split(".")):
        raise Cannot(f"`--python {version}` asks for another interpreter than the one the factory pins (Python {pin['python']}, here "
                     f"{have}): the interpreter is the factory's to choose, so nothing was run")
    wants = [d.strip() for d in meta.get("dependencies") or []]
    installed = []
    if wants:
        reqs = home / "requirements.txt"
        reqs.write_text("".join(d + "\n" for d in wants))
        run("pip", "install", "--no-config", "--quiet", "--no-build", "--index-url", index, *offline, "--python", str(python), "-r", str(reqs))
        for sp in sorted(venv.glob("lib/python*/site-packages")) + sorted(venv.glob("Lib/site-packages")):
            installed += sorted(q.name[:-len(".dist-info")] for q in sp.glob("*.dist-info"))
    if interpreter_record(rec["real"])["sha256"] != rec["sha256"]:
        raise Cannot("the interpreter changed while its environment was prepared; nothing was run")
    return {"python": str(python), "read": interpreter_places(str(python)),
            "settings": {"package_index": index, "pin_from": pin.get("from"), "uv_configuration": "only the file the tool wrote (--no-config)",
                         "installed": installed, "only_wheels": True},
            "interpreter": {**rec, "version": have, "pinned": str(pin["python"]), "found_by": "uv python find, among uv's own installs and the system's",
                            "chosen_by": "the tool, from the factory's pin; never the script's header or its folder"},
            "how": f"a throwaway environment made before the script started from Python {have} as the factory pins it ({rec['real']}, "
                   f"sha256 {rec['sha256'][:16]}), then its inline dependencies from wheels only, from {index}; the script can read it and "
                   "cannot write it"}


# ---- the kernel sandbox -----------------------------------------------------------------
def landlock() -> int:
    """The version of the kernel's Landlock this machine has, or 0: Linux 5.13 and later, where it is switched on."""
    if not sys.platform.startswith("linux"):
        return 0
    try:
        v = ctypes.CDLL(None, use_errno=True).syscall(444, None, 0, 1)
    except (OSError, AttributeError):
        return 0
    return v if v > 0 else 0


def seatbelt() -> bool:
    """Has this machine macOS's Seatbelt, as /usr/bin/sandbox-exec? Apple marks sandbox-exec deprecated in its manual page,
    and ships it, and its own tools and others' (Claude Code's sandbox-runtime, OpenAI's Codex CLI, Bazel) use it."""
    return sys.platform == "darwin" and os.access(SANDBOX_EXEC, os.X_OK)


def backend() -> str | None:
    """The kernel sandbox of this machine, chosen here and nowhere else: `landlock` on Linux with Landlock, `seatbelt` on
    macOS, None elsewhere (then a script runs `scratch-only`, and every tool says so)."""
    if landlock():
        return LANDLOCK
    if seatbelt():
        return SEATBELT
    return None


# ---- Seatbelt (macOS) ----------------------------------------------------------------------
# A profile in SBPL, the Scheme-like language of macOS's sandbox, made from the same lists Landlock is given; sandbox-exec
# applies it and then starts the command, and every process the command starts inherits it. What this relied on, read on
# 2026-11-30: the README of Claude Code's sandbox-runtime (github.com/anthropic-experimental/sandbox-runtime: sandbox-exec with
# a profile generated per run, the network denied unless allowed, socket files blocked by default, Apple events and `open` as a
# way out of the sandbox); the generators of ai-jail (src/sandbox/seatbelt.rs: `sandbox-exec -p PROFILE`, `(deny default)`, a
# locked-down read list of /System, /usr, /Library, /dev and /private/var/db, paths made canonical first), landstrip
# (src/macos.rs: `(deny default)` then allows, the last matching rule wins, strings escaped), agent-code-lib
# (src/sandbox/seatbelt.rs: a subpath rule matches the real path, so /tmp is /private/tmp) and birdcage (src/macos.rs:
# `(allow file-read-metadata)`); and an article on the Codex CLI's sandbox (codex.danielvaughan.com, 2026-05-03: the profile is
# passed with -p, symbolic links resolved before the policy is written). Every path is written here as its real path.
MAC_SYSTEM_FOLDERS = ("/System", "/usr", "/bin", "/sbin", "/private/etc", "/private/var/db/timezone", "/private/var/db/dyld",
                      "/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", "/dev/tty", "/dev/fd")
DIRECTORY_SERVICE = "com.apple.system.opendirectoryd.libinfo"  # names of users and groups (getpwuid), which Python and DuckDB may ask
NAME_SERVICE = "com.apple.dnssd.service"  # host names (getaddrinfo), for a run the network is allowed to


def _sbpl(path: str) -> str:
    """A path as an SBPL string; a path with a control character is refused, never written into a profile."""
    if any(ord(c) < 32 or ord(c) == 127 for c in str(path)):
        raise Cannot(f"the path {str(path)!r} has a control character, and is not written into a sandbox profile")
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


def seatbelt_profile(read: list, write: list, listed: list = (), network: bool = False) -> str:
    """The Seatbelt profile of a sandboxed script: everything denied but what is listed here. `read`: read, run and map as code (a
    folder with all below it); `write`: that and write; `listed`: folders it may list and not read a file of; `network`: whether
    it may reach the network (the unblinding's fetch only). The paths are taken as given (the caller gives real paths)."""
    def block(ops: str, filt: str, paths) -> list:
        paths = list(dict.fromkeys(str(q) for q in paths))
        return [f"(allow {ops}", *[f"  ({filt} {_sbpl(q)})" for q in paths], ")"] if paths else []
    lines = ["(version 1)",
             "(deny default)",
             "; Apple's base profile for a process to start at all (dyld, the system libraries, a few system services);",
             "; without it the interpreter is killed before its first line (seen on macOS 26, 2026-11-30). It opens no user file.",
             '(import "system.sb")',
             "; the science factory's sandbox around one script (tools/sandbox.py): what is not allowed here is denied",
             "(allow process-fork)",
             "(allow signal (target same-sandbox))",
             "(allow process-info* (target same-sandbox))",
             "(allow sysctl-read)",
             "(allow file-read-metadata)",
             "(allow ipc-posix-sem)",
             f'(allow mach-lookup (global-name "{DIRECTORY_SERVICE}"))',
             "; read, run and map as code",
             *block("file-read* process-exec file-map-executable", "subpath", read),
             "; write as well",
             *block("file-read* file-write* process-exec file-map-executable", "subpath", write),
             "; list, and read no file of",
             *block("file-read-data", "literal", listed)]
    if network:
        lines += ["; the network, for this run only", "(allow network-outbound)", "(allow system-socket)",
                  f'(allow mach-lookup (global-name "{NAME_SERVICE}"))']
    else:
        lines += ["; no network: nothing above allows it"]
    return "\n".join(lines) + "\n"


def ledger_profile(ledger_dir: Path) -> str:
    """The Seatbelt profile of the agent's session in local mode: everything allowed but writing the ledger's folder, moving or
    removing a folder on the way to it, linking a file of it elsewhere, and the two ways a session could have a program
    outside the sandbox act for it (Apple events, and `open`, which asks launchd to start an application)."""
    real = Path(os.path.realpath(ledger_dir))
    ancestors = [q for q in real.parents if str(q) != q.anchor]
    return "\n".join(["(version 1)",
                      "(allow default)",
                      "; the science factory's local harness (tools/sandbox.py): the acts ledger is read, never written",
                      "(deny file-write* file-link",
                      f"  (subpath {_sbpl(real)})",
                      *[f"  (literal {_sbpl(q)})" for q in ancestors],
                      ")",
                      "(deny appleevent-send)",
                      "(deny lsopen)"]) + "\n"


def _confine(read: list, write: list, listed: list = ()) -> str | None:
    """From here on this process and everything it starts may open only what is listed: `read` to read (a folder with all
    below it), `write` to write, and `listed`, folders it may list and not read a file of (A7-02: a plan's step finds the
    bound modules beside its script, and reads only those). Returns why it could not, or None when it is done."""
    libc = ctypes.CDLL(None, use_errno=True)
    v = libc.syscall(444, None, 0, 1)
    if v <= 0:
        return "the kernel has no Landlock"
    handled = (1 << (13 if v == 1 else 14 if v == 2 else 15 if v in (3, 4) else 16)) - 1  # every kind of file access this kernel knows
    if v >= 6:  # also: no abstract socket and no signal to anything outside the sandbox
        class Attr(ctypes.Structure):
            _fields_ = [("fs", ctypes.c_uint64), ("net", ctypes.c_uint64), ("scoped", ctypes.c_uint64)]
        attr = Attr(handled, 0, 1 | 2)
    else:
        class Attr(ctypes.Structure):
            _fields_ = [("fs", ctypes.c_uint64)]
        attr = Attr(handled)
    ruleset = libc.syscall(444, ctypes.byref(attr), ctypes.sizeof(attr), 0)
    if ruleset < 0:
        return f"the kernel refused the rule set (errno {ctypes.get_errno()})"

    class Rule(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("allowed", ctypes.c_uint64), ("fd", ctypes.c_int32)]

    for paths, access in ((read, 1 | 4 | 8), (write, handled), (listed, 8)):  # execute, read a file, list a folder; everything; list only
        for q in paths:
            if access == 8 and not os.path.isdir(q):
                continue
            try:
                fd = os.open(q, os.O_PATH | os.O_CLOEXEC)
            except OSError:
                continue
            allowed = access & handled if os.path.isdir(q) else access & handled & (1 | 2 | 4 | (1 << 14) | (1 << 15))
            rule = Rule(allowed, fd)
            if libc.syscall(445, ruleset, 1, ctypes.byref(rule), 0) != 0:
                return f"the kernel refused a rule for {q} (errno {ctypes.get_errno()})"
            os.close(fd)
    if libc.prctl(38, 1, 0, 0, 0) != 0 or libc.syscall(446, ruleset, 0) != 0:
        return f"the kernel refused to apply the rule set (errno {ctypes.get_errno()})"
    return None


# ---- the guard of the acts ledger (local mode) -----------------------------------------
# In local mode the acts by people are written to a ledger the agent's sandbox may read and never write
# (factory/harnesses/local/). Its protection is held behind this one interface, with a backend for each system:
# `ledger_guard()` says which backend this machine has and what it holds, and `ledger_command(ledger_dir, argv)` gives the
# command that starts `argv` with the guard on, for it and everything it starts: Landlock on Linux (this file, as
# `--deny-ledger`, confines itself and becomes the command; `deny_ledger` does it in the calling process), Seatbelt on macOS
# (sandbox-exec with `ledger_profile`). With no backend, local acts still work, and every standing and the settings check
# say so.
NO_KERNEL_GUARD = "the agent's sandbox is not enforced by the kernel here: the claude-code harness's write-deny settings are the only guard of the ledger"


def ledger_guard() -> dict:
    """{"backend": "landlock", "seatbelt" or None, "version", "kernel": whether the kernel can deny the agent's sandbox writes to
    the ledger, "words"}."""
    chosen = backend()
    if chosen == LANDLOCK:
        v = landlock()
        return {"backend": LANDLOCK, "version": v, "kernel": True,
                "words": f"the kernel (Landlock {v}) keeps a session started by the local harness from writing the ledger"}
    if chosen == SEATBELT:
        import platform
        v = platform.mac_ver()[0] or "unknown"
        return {"backend": SEATBELT, "version": v, "kernel": True,
                "words": f"the kernel (Seatbelt, macOS {v}, through sandbox-exec) keeps a session started by the local harness from "
                         "writing the ledger"}
    return {"backend": None, "version": 0, "kernel": False, "words": NO_KERNEL_GUARD}


def ledger_command(ledger_dir: Path, argv: list) -> tuple:
    """(the command that runs `argv` with the ledger's guard on, why there is no guard or None). With no backend the command is
    `argv` itself, and the reason says so."""
    chosen = backend()
    if chosen == LANDLOCK:
        return [sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}", str(THIS), "--deny-ledger",
                str(Path(ledger_dir).resolve()), "--", *map(str, argv)], None
    if chosen == SEATBELT:
        return [SANDBOX_EXEC, "-p", ledger_profile(Path(ledger_dir)), *map(str, argv)], None
    return list(map(str, argv)), NO_KERNEL_GUARD


def writable_all_but(denied: Path) -> list:
    """Every path a sandboxed session may write so that it can write anything but `denied` and what lies below it: at each
    folder on the way down from the root, everything beside the way; below `denied`, nothing. Landlock grants and never
    denies, so this is how one folder is kept out. A new file cannot be made directly in a folder on the way (the
    repository's top among them); everything beside the way is writable as it is."""
    denied = Path(os.path.abspath(denied))
    out, here = [], Path(denied.anchor)
    for part in denied.relative_to(denied.anchor).parts:
        with contextlib.suppress(OSError):
            out += [str(here / n) for n in sorted(os.listdir(here)) if n != part]
        here = here / part
    return out


def deny_ledger(ledger_dir: Path) -> str | None:
    """Put the ledger's guard on for this process and everything it starts: read and run anything, write anything but the
    ledger's folder. Returns why it could not, or None when it is on. Landlock only: Seatbelt is put on by starting a command
    under it (`ledger_command`)."""
    guard = ledger_guard()
    if guard["backend"] == SEATBELT:
        return "Seatbelt is put on by starting a command under sandbox-exec (sandbox.ledger_command), not in a running process"
    if guard["backend"] != LANDLOCK:
        return guard["words"]
    return _confine(read=["/"], write=writable_all_but(Path(ledger_dir)))


def _try(must_not_read: list, must_not_write: list, no_network: bool = False) -> tuple:
    """After the sandbox is on: try each thing that must fail (with `no_network`, reaching the network too). (what was tried and
    kept out, what was NOT kept out)."""
    kept_out, leaks = [], []
    for q in must_not_read:
        try:
            if os.path.isdir(q):
                os.listdir(q)
            elif os.path.lexists(q):
                os.close(os.open(q, os.O_RDONLY))
            else:
                continue
            leaks.append(f"could read {q}")
        except PermissionError:
            kept_out.append(f"read {q}")
        except OSError:
            continue
    for q in must_not_write:
        probe = os.path.join(q, f".sf-sandbox-probe-{os.getpid()}") if os.path.isdir(q) else q
        try:
            if os.path.isdir(q):
                os.close(os.open(probe, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
                os.unlink(probe)
            elif os.path.lexists(q):
                os.close(os.open(q, os.O_WRONLY | os.O_APPEND))
            else:
                continue
            leaks.append(f"could write {q}")
        except PermissionError:
            kept_out.append(f"write {q}")
        except OSError:
            continue
    if no_network:
        reached = _reach_the_network()
        if reached is True:
            leaks.append("could reach the network (a connection to 127.0.0.1 was attempted, not refused by the sandbox)")
        elif reached is False:
            kept_out.append("the network (a connection to 127.0.0.1)")
    return kept_out, leaks


def _reach_the_network() -> bool | None:
    """Try to connect to a port of this machine's loopback address: False when the sandbox refused it (EPERM, EACCES), True when
    it was let through (connected, or refused by the port itself), None when the answer says neither."""
    import errno
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    except PermissionError:
        return False
    except OSError:
        return None
    with s:
        s.settimeout(2)
        code = s.connect_ex(("127.0.0.1", 9))
    if code in (errno.EPERM, errno.EACCES):
        return False
    return True if code in (0, errno.ECONNREFUSED) else None


def _own_children() -> list:
    """The processes whose parent is this one, read where a confined process can still read it."""
    out = []
    with contextlib.suppress(OSError, ValueError):
        for task in os.listdir("/proc/self/task"):
            out += [int(x) for x in Path(f"/proc/self/task/{task}/children").read_text().split()]
    return out


def inside(spec_path: str, fd: int) -> int:
    """The keeper: run as `sandbox.py --inside SPEC FD` by `run_sandboxed`, and by nothing else. Makes the script's process,
    which confines itself, tries the sandbox, reports on FD and becomes the script; then adopts and ends what the script
    leaves, and exits with the script's exit code."""
    spec = json.loads(Path(spec_path).read_text())
    report = {"applied": False, "tried": [], "why_not": None}

    fd_again = os.dup(fd)  # the keeper's own, for what it says after the script has ended
    os.set_inheritable(fd_again, False)
    pipe = os.fdopen(fd, "w")  # the report of the sandbox, written by the process that becomes the script and closed before it does

    def say(last: bool = True) -> None:
        pipe.write(json.dumps(report) + "\n")
        pipe.flush()
        if last:
            pipe.close()
    if sys.platform.startswith("linux"):
        with contextlib.suppress(OSError, AttributeError):
            ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0)  # PR_SET_CHILD_SUBREAPER: the script's orphans come here
    # The process that becomes the script confines itself, after it is forked and before it runs anything of the script's: so
    # the kernel sandbox can give it its own entry in /proc (DuckDB, among others, reads /proc/self/cgroup to start), and no
    # other process's. It tries the sandbox, writes the report, closes the report, and only then becomes the script.
    try:
        pid = os.fork()
    except OSError as e:
        report["why_not"] = f"the script's process could not be made ({e})"
        say()
        return 127
    if pid == 0:  # the process that will be the script
        try:
            os.setsid()
            if spec["kernel"] == SEATBELT:  # the second stage, under the profile, tries the sandbox, reports, and becomes the script
                second = {"must_not_read": spec["must_not_read"], "must_not_write": spec["must_not_write"],
                          "no_network": not spec.get("network"), "argv": spec["argv"], "cwd": spec["cwd"]}
                os.set_inheritable(fd, True)
                try:
                    os.execve(SANDBOX_EXEC, [SANDBOX_EXEC, "-p", spec["profile"], spec["argv"][0], "-I", "-S", "-B", "-X",
                                             f"pycache_prefix={NO_BYTECODE}", str(THIS), "--confined", str(fd), json.dumps(second)], spec["env"])
                except OSError as e:
                    report["why_not"] = f"{SANDBOX_EXEC} could not be started ({e})"
                    say()
                    os._exit(120)
            if spec["kernel"]:
                why = _confine([*spec["read"], f"/proc/{os.getpid()}"], spec["write"], spec.get("list") or [])
                if why:
                    report["why_not"] = why
                    say()
                    os._exit(120)
                report["applied"] = True
                report["tried"], leaks = _try(spec["must_not_read"], spec["must_not_write"])
                if leaks or not report["tried"]:
                    report["why_not"] = "the sandbox was applied and did not hold: " + ("; ".join(leaks) or "nothing could be tried")
                    say()
                    os._exit(123)
            else:
                report["why_not"] = spec.get("why_no_kernel") or "this machine has no kernel sandbox"
            say()
            null = os.open(os.devnull, os.O_RDONLY)
            os.dup2(null, 0)
            os.chdir(spec["cwd"])
            os.execve(spec["argv"][0], spec["argv"], spec["env"])
        except BaseException as e:  # noqa: BLE001  nothing of the script ran
            with contextlib.suppress(BaseException):
                os.write(2, f"could not run: {e}\n".encode())
            os._exit(127)
    pipe.close()  # the keeper's copy: the report is the script's process's, written before it became the script
    pipe = os.fdopen(fd_again, "w")

    class _Proc:
        pid = 0

        @staticmethod
        def wait():
            return os.waitstatus_to_exitcode(os.waitpid(_Proc.pid, 0)[1])
    proc = _Proc
    proc.pid = pid
    code = proc.wait()
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(proc.pid, signal.SIGKILL)
    ended = set()
    for _ in range(400):  # whatever the script left has this process as its parent now
        left = _own_children()
        if not left:
            break
        for pid in left:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(pid, signal.SIGKILL)
                ended.add(pid)
            with contextlib.suppress(ChildProcessError, OSError):
                os.waitpid(pid, 0)
    with contextlib.suppress(OSError, ValueError):
        pipe.write(json.dumps({"ended": len(ended)}) + "\n")
        pipe.close()
    return code if code >= 0 else 128 - code


def confined(fd: int, second: str) -> int:
    """The second stage with Seatbelt: run as `sandbox.py --confined FD SPEC` by the keeper, through sandbox-exec, so under the
    profile already. Tries the sandbox, reports on FD, and becomes the script (its environment is this process's own)."""
    spec = json.loads(second)
    report = {"applied": True, "tried": [], "why_not": None}
    pipe = os.fdopen(fd, "w")
    try:
        report["tried"], leaks = _try(spec["must_not_read"], spec["must_not_write"], no_network=spec["no_network"])
        if leaks or not report["tried"]:
            report["why_not"] = "the sandbox was applied and did not hold: " + ("; ".join(leaks) or "nothing could be tried")
        pipe.write(json.dumps(report) + "\n")
        pipe.close()
        if report["why_not"]:
            return 123
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
        os.chdir(spec["cwd"])
        os.execv(spec["argv"][0], spec["argv"])
    except BaseException as e:  # noqa: BLE001  nothing of the script ran
        with contextlib.suppress(BaseException):
            os.write(2, f"could not run: {e}\n".encode())
        return 127


def children() -> list:
    """The processes whose parent is this one, as (pid, still running). Read from /proc; empty where there is none."""
    out = []
    try:
        names = os.listdir("/proc")
    except OSError:
        return out
    for name in names:
        if name.isdigit():
            try:
                after = Path(f"/proc/{name}/stat").read_text().rsplit(")", 1)[1].split()
            except (OSError, IndexError):
                continue
            if int(after[1]) == os.getpid():
                out.append((int(name), after[0] != "Z"))
    return out


def run_sandboxed(argv: list, cwd: Path, env: dict, scratch: Path, read: list, write: list, never_read: list = (),
               never_write: list = (), kernel: bool | None = None, merged: bool = False, inherit: bool = False,
               on_start=None, listed: list = (), network: bool = False) -> dict:
    """Run one command and wait until nothing it started is left. `argv[0]` is an interpreter by its path.
    Returns {code, out, err, ended, left_alive, confined, sandbox, not_run}: `confined` is `kernel` only when the
    keeper reported that the sandbox was applied and that every trial against it failed; `sandbox` is that report, with
    what the script could read and write. `kernel=None` uses the kernel sandbox when the machine has one; then a sandbox
    that cannot be applied or does not hold is an exit code of 120 to 123, `not_run` is true and the script did not
    run. With `inherit` the script prints straight to the caller's own output and nothing is captured. `on_start`, when
    given, is called with the keeper's process id as soon as it is started. `network`: whether the script may reach the
    network where the kernel sandbox can deny it (Seatbelt; Landlock does not mediate it); the unblinding's fetch alone asks for it.
    The kernel sandbox is the machine's own (`backend`); `kernel=False` runs without one, `kernel=True` insists on one."""
    chosen = backend() if kernel is None else ((backend() or LANDLOCK) if kernel else None)
    use_kernel = bool(chosen)
    for q in write:  # a script never gets to write where the tools run from
        for mine in (own_environment(), TOOLS):
            if Path(os.path.realpath(mine)).is_relative_to(Path(os.path.realpath(q))):
                raise Cannot(f"the place the script may write ({q}) holds what the tool itself runs from ({mine}); nothing is run")
    if sys.platform.startswith("linux"):
        with contextlib.suppress(OSError, AttributeError):
            ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0)  # orphans the keeper could not end come to us
    (scratch / "kept-out.txt").write_text("a script inside the sandbox cannot read this\n")
    real = os.path.realpath if chosen == SEATBELT else str  # Seatbelt matches a path as the kernel resolves it
    system = MAC_SYSTEM_FOLDERS if chosen == SEATBELT else SYSTEM_FOLDERS
    readable = [q for q in dict.fromkeys(real(q) for q in [*system, *map(str, read), str(THIS)]) if os.path.exists(q)]
    writable = [q for q in dict.fromkeys(real(q) for q in [*map(str, write), *WRITABLE_DEVICES, SHARED_MEMORY]) if os.path.exists(q)]
    listable = [q for q in dict.fromkeys(real(q) for q in map(str, listed)) if os.path.isdir(q)]  # folders it may list, not read a file of
    profile = seatbelt_profile(readable, writable, listable, network=network) if chosen == SEATBELT else None
    try:
        shared_before = set(os.listdir(SHARED_MEMORY))
    except OSError:
        shared_before = None
    must_not_read = [str(scratch / "kept-out.txt"), *map(str, never_read)]
    must_not_write = [str(scratch), str(own_environment()), str(TOOLS), *map(str, never_write)]
    spec = {"kernel": chosen or False, "argv": [str(w) for w in argv], "cwd": str(cwd), "env": env, "read": readable,
            "write": writable, "list": listable, "must_not_read": must_not_read, "must_not_write": must_not_write,
            "profile": profile, "network": bool(network),
            "why_no_kernel": None if use_kernel else ("this machine has no kernel sandbox (neither Landlock, on Linux 5.13 or later with "
                                                      "Landlock switched on, nor Seatbelt, on macOS)"
                                                      if not backend() else "the caller asked for no kernel sandbox")}
    spec_file = scratch / "sandbox-spec.json"
    spec_file.write_text(json.dumps(spec))
    out_file, err_file = scratch / "stdout.txt", scratch / "stderr.txt"
    before = None if use_kernel else snapshot()
    sys.stdout.flush()
    sys.stderr.flush()
    r, w = os.pipe()
    try:
        with out_file.open("w") as o, err_file.open("w") as e:
            proc = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={NO_BYTECODE}", str(THIS), "--inside", str(spec_file), str(w)], cwd=str(scratch),
                                    env=env, stdin=subprocess.DEVNULL, stdout=None if inherit else o,
                                    stderr=None if inherit else (subprocess.STDOUT if merged else e),
                                    start_new_session=True, pass_fds=(w,))
            os.close(w)
            w = None
            if on_start is not None:
                on_start(proc.pid)
            with os.fdopen(r, "r") as f:
                r = None
                said = f.read()
            code = proc.wait()
    except (OSError, subprocess.SubprocessError) as failure:
        for fd in (r, w):
            if fd is not None:
                with contextlib.suppress(OSError):
                    os.close(fd)
        return {"code": 127, "out": "", "err": f"could not run: {failure}", "ended": 0, "left_alive": 0, "confined": SCRATCH_ONLY,
                "not_run": True, "sandbox": {"applied": False, "why_not": f"the keeper could not be started: {failure}"}}
    lines = [ln for ln in said.splitlines() if ln.strip()]
    try:
        report = json.loads(lines[0])
    except (ValueError, IndexError):
        said_err = "" if inherit else " ".join(err_file.read_text(errors="replace").split())[-300:]
        report = {"applied": False, "tried": [], "why_not": "the keeper gave no report" + (f" (it said: {said_err})" if said_err else "")}
        code = code or 124
    ended = 0
    with contextlib.suppress(ValueError, IndexError, KeyError, TypeError):
        ended = int(json.loads(lines[1])["ended"])  # what the keeper ended itself, before it reported
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(proc.pid, signal.SIGKILL)
    for _ in range(200):  # until nothing is left; a process that starts another while it is being ended is met again
        left = children()
        if not left:
            break
        for pid, running in left:
            ended += running
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(pid, signal.SIGKILL)
            with contextlib.suppress(ChildProcessError):
                os.waitpid(pid, 0)
    left_alive = len([1 for _pid, running in children() if running])
    held = bool(use_kernel and report.get("applied") and report.get("tried") and not report.get("why_not"))
    sandbox = {"applied": held, "tried_and_kept_out": report.get("tried") or [], "why_not": report.get("why_not"),
             "could_read": readable if held else "anything its user can", "could_write": writable if held else "anything its user can",
             **({"could_list_only": listable} if listable and held else {}),
             "kernel": chosen, "landlock": landlock(),
             "network": (("allowed for this run" if network else "kept out, and tried") if chosen == SEATBELT
                         else "not kept from it (Landlock does not mediate it)" if chosen else "not kept from it"),
             **({"profile_sha256": hashlib.sha256(profile.encode()).hexdigest()} if profile else {}),
             "not_kept_from": NOT_KEPT_FROM_SEATBELT if chosen == SEATBELT else NOT_KEPT_FROM, "duckdb": DUCKDB_LOCK}
    if shared_before is not None:
        left = []
        with contextlib.suppress(OSError):
            for name in sorted(set(os.listdir(SHARED_MEMORY)) - shared_before):
                with contextlib.suppress(OSError):
                    if os.lstat(os.path.join(SHARED_MEMORY, name)).st_uid == os.getuid():
                        left.append(name)
        sandbox["left_in_shared_memory"] = left
    if before is not None:
        moved = changed_since(before)
        sandbox["what_the_tools_run_from"] = ("changed while the script ran: " + ", ".join(moved[:6])) if moved else "unchanged, by size and time"
        sandbox["tools_changed"] = moved
    return {"code": code, "out": out_file.read_text(errors="replace"), "err": "" if merged else err_file.read_text(errors="replace"),
            "ended": ended, "left_alive": left_alive, "confined": KERNEL if held else SCRATCH_ONLY, "sandbox": sandbox,
            "not_run": bool(use_kernel and not held)}


# ---- the one sandboxed run -------------------------------------------------------------------
SCRATCH_WRITES = ("work", "tmp", "cache", "home")  # what a script may write: these folders of its scratch folder, and nothing else


class Prepared:
    """A script made ready to run in the sandbox, the one way the tools run one (an analysis and its recheck, a notebook's
    export, a plan's step): its interpreter prepared (`prepare_interpreter`, which raises Cannot),
    its environment built (`minimal_environment`), what it may read and write listed; `run` starts it, as often as asked, in
    the same folder, sandbox and interpreter. Each place keeps its own checks before, its own inputs, and its own words after."""

    def __init__(self, launcher_words: list, script: Path, scratch: Path, *, pin: dict, untrusted: list, mark: tuple,
                 passes: dict | None = None):
        ready = prepare_interpreter(list(launcher_words), script, scratch / "private", pin=pin, untrusted=untrusted)
        self.scratch, self.python, self.how, self.settings = scratch, ready["python"], ready["how"], ready["settings"]
        self.interpreter = ready.get("interpreter")
        self.env = minimal_environment(scratch, self.python, passes, mark=mark)
        self.read = [*ready["read"], str(scratch / "private")]

    def run(self, words: list, cwd: Path, also_read: list = (), also_list: list = (), **how) -> dict:
        """`python WORDS` in the sandbox; `how` is `run_sandboxed`'s never_read, never_write, kernel, merged, inherit, on_start and network.
        `also_read` are files and folders it may read besides its own; `also_list`, folders it may list and not read (A7-02)."""
        return run_sandboxed([self.python, *words], cwd, self.env, self.scratch, [*self.read, *also_read],
                          [str(self.scratch / sub) for sub in SCRATCH_WRITES], listed=list(also_list), **how)


def judged(ran: dict, who: str, shown: int = 5) -> dict:
    """What went wrong in a sandboxed run, in words that name who ran: `not_run` (why the sandbox was not up), `left_alive`,
    `tools_changed` (the first `shown` files named); each None when it did not happen."""
    report = ran["sandbox"]
    return {"not_run": str(report.get("why_not")) if ran.get("not_run") else None,
            "left_alive": f"{who} left {ran['left_alive']} process(es) running that could not be ended" if ran["left_alive"] else None,
            "tools_changed": (f"{who} ran without a kernel sandbox, and what the tools run from changed while it ran ("
                              + ", ".join(report["tools_changed"][:shown]) + ")") if report.get("tools_changed") else None}


def make_scratch(prefix: str) -> Path:
    """A new scratch folder with the places every script is given: work, tmp, cache, home; and `private`, which
    the script is never allowed to write (the prepared interpreter goes there)."""
    scratch = Path(tempfile.mkdtemp(prefix=prefix)).resolve()
    for sub in (*SCRATCH_WRITES, "private"):
        (scratch / sub).mkdir()
    guard_folder(scratch).mkdir()
    (guard_folder(scratch) / "sitecustomize.py").write_text(DUCKDB_GUARD)
    return scratch


def sha256(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--inside":
        sys.exit(inside(sys.argv[2], int(sys.argv[3])))
    if sys.argv[1:] == ["--selftest"]:  # tools/selftests/sandbox.py, run from its source text in this file's own globals
        _path = TOOLS / "selftests" / "sandbox.py"
        exec(compile(_path.read_text(encoding="utf-8"), str(_path), "exec", dont_inherit=True), globals())
        sys.exit(selftest())  # noqa: F821  defined by the file just run
    if len(sys.argv) == 4 and sys.argv[1] == "--confined":
        sys.exit(confined(int(sys.argv[2]), sys.argv[3]))
    if len(sys.argv) > 4 and sys.argv[1] == "--deny-ledger" and sys.argv[3] == "--":
        why = deny_ledger(Path(sys.argv[2]))
        if why:
            print(f"the ledger's guard could not be put on: {why}", file=sys.stderr)
            sys.exit(120)
        os.execvp(sys.argv[4], sys.argv[4:])
    print("sandbox.py is used by the tools of this package (tools/sf.py, tools/explore.py, the local harness); its one command for "
          "people is `sandbox.py --selftest`", file=sys.stderr)
    sys.exit(2)
