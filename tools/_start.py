# _start: how every tool and harness script of this factory starts, held once. Not a command, and not imported.
#
# Each tool (tools/*.py) and each harness script (factory/harnesses/*/*.py) begins, after `import sys` and before any
# other import, with the same stub (check_factory.py's self-test checks that every one of them does):
#
#     sys.dont_write_bytecode = True
#     # (two lines of comment)
#     _start = __file__.replace("\\", "/").rpartition("/")[0] + "/_start.py"
#     exec(compile(open(_start, encoding="utf-8").read(), _start, "exec", dont_inherit=True), globals())
#
# (a harness script names "/../../../tools/_start.py"). This file is read and compiled from its source text and run in
# the tool's own globals, so nothing is imported to run it and no bytecode can stand in for it, and it does what the
# block that stood in each file did. When the file runs as a program: run again in a clean Python (no PYTHON variable, user
# site, start-up file or cached bytecode), unless it is exactly that start already (A7-05); there, refuse a uv setting in
# the environment that chooses its packages or its Python (A7-08) and a uv configuration uv read for it (A6-09), put the
# packages the file declares on the import path by hand and last, and take the file's own folder off the path. Whether it runs as a
# program or is loaded by another tool, it then leaves `_source_spec` and `neighbour` in the file's globals: another
# file of this package, loaded from its source text by its path, never from bytecode and never by a name that something
# beside it could take (docs/WHAT-IS-ENFORCED.md, rows 1.19 and 1.34). It has no docstring: run in a tool's globals, a
# docstring here would become the tool's own `__doc__`, which is the tool's help.
#
# uv's settings that choose a tool's packages, its index, its Python or a project (A7-08). uv reads them from the environment
# before any line here runs, with `--no-config` too (which stops only the discovery of files), so a tool started with one of
# them set refuses, naming it, before it imports a package; and no environment the tools hand to uv carries one
# (tools/sandbox.py). Read from uv's own list of variables (uv 0.11): a name here, or a name that begins with a prefix here.
_UV_CHOOSES = ("UV_CONFIG_FILE", "UV_DEFAULT_INDEX", "UV_EXTRA_INDEX_URL", "UV_FIND_LINKS", "UV_INSECURE_HOST", "UV_KEYRING_PROVIDER",
               "UV_MANAGED_PYTHON", "UV_NO_MANAGED_PYTHON", "UV_SYSTEM_PYTHON", "UV_PYPY_INSTALL_MIRROR", "UV_OVERRIDE", "UV_CONSTRAINT",
               "UV_BUILD_CONSTRAINT", "UV_PRERELEASE", "UV_RESOLUTION", "UV_FORK_STRATEGY", "UV_TORCH_BACKEND", "UV_ENV_FILE",
               "UV_NO_BUILD_ISOLATION", "UV_WORKING_DIRECTORY", "UV_WORKING_DIR")
_UV_CHOOSES_PREFIXES = ("UV_INDEX", "UV_PYTHON", "UV_PROJECT", "UV_EXCLUDE", "UV_NO_BINARY")
_UV_CHOOSES_NOT = ("UV_PYTHON_DOWNLOADS",)  # whether uv may download a Python, never which: the tools set it themselves where they run uv


def _uv_choosing(environ) -> list:
    """The names, sorted, of uv's settings in `environ` (set and not empty) that choose packages, an index, the Python or a project."""
    return sorted(k for k, v in environ.items() if v and k not in _UV_CHOOSES_NOT
                  and (k in _UV_CHOOSES or k.startswith(_UV_CHOOSES_PREFIXES)))


_SF_POSIX = "posix" in sys.builtin_module_names
_SF_OS = __import__("posix" if _SF_POSIX else "nt")  # built into the interpreter: nothing is read from a file to import it


def _sf_no_bytecode_paths() -> tuple:
    """The bytecode folders a clean start of this package names, none of which can exist: on POSIX one path under /dev/null;
    elsewhere a folder named for the start in the temporary folder (the one tools/sandbox.py names, or one with the pid of the
    process that restarted this one), which is checked not to exist."""
    if _SF_POSIX:
        return ("/dev/null/sf-no-bytecode",)
    temps = [_SF_OS.environ.get(k) for k in ("TMPDIR", "TEMP", "TMP") if _SF_OS.environ.get(k)]
    return tuple(t.rstrip("\\/") + "\\" + n for t in temps for n in ("sf-no-bytecode", f"sf-no-bytecode-{_SF_OS.getppid()}"))


def _sf_restarted():
    """None when this process is exactly the clean start this file makes (A7-05): started with the very words of the restart
    (-I -S -B -X pycache_prefix=<a path it names>), with exactly those flags and that one -X option, no other option that
    changes how code is read (-O, -i, -v, -d, dev mode, frozen modules off), and a bytecode folder that does not exist, so no
    bytecode is read from it. "not quite" when it was started with those very words and yet is not that state (it is
    refused, and never restarted again, so it cannot loop); "no" otherwise, when the tool restarts. Only the interpreter's
    built-in modules are used here: nothing is read from a file before the state is known."""
    given = list(getattr(sys, "orig_argv", [])[1:6])
    paths = _sf_no_bytecode_paths()
    if given[:4] != ["-I", "-S", "-B", "-X"] or len(given) != 5 or given[4] not in ["pycache_prefix=" + q for q in paths]:
        return "no"
    at = given[4].partition("=")[2]
    try:
        _SF_OS.stat(at)
        there = True
    except OSError:
        there = False
    f = sys.flags
    exact = (sys.pycache_prefix == at and dict(sys._xoptions) == {"pycache_prefix": at} and not there
             and f.isolated and f.no_site and f.dont_write_bytecode and f.ignore_environment and f.no_user_site and f.safe_path
             and not (f.inspect or f.interactive or f.optimize or f.verbose or f.debug or f.dev_mode))
    return None if exact else "not quite"


if __name__ == "__main__":
    _sf_state = _sf_restarted()
    if _sf_state == "not quite":
        sys.stderr.write("REFUSED: THIS PYTHON WAS STARTED WITH THE WORDS OF THE TOOL'S CLEAN START BUT IS NOT THAT START (" + " ".join(
                         getattr(sys, "orig_argv", [])[1:9])[:300] + "): ANOTHER OPTION, OR A BYTECODE FOLDER THAT EXISTS. NOTHING WAS "
                         "RUN. Start the tool with `uv run --no-config " + sys.argv[0] + " ...`.\n")
        sys.exit(2)
if __name__ == "__main__" and _sf_state == "no":
    # A clean start. This tool runs itself again in a Python that reads no PYTHON variable, no user site, no start-up
    # file (.pth, sitecustomize), no cached bytecode and not the folder this file is in, so that none of those can change what
    # it does. Nothing is imported first: the restart uses the interpreter's built-in modules only, so a bytecode folder or
    # an option of the caller's has nothing to load (A7-05), and the checks below run in the clean start.
    # What a hostile environment ran before this line has already run: a stated limit (docs/WHAT-IS-ENFORCED.md).
    _sf_file = __file__ if __file__.startswith("/") or ":" in __file__[:3] else _SF_OS.getcwd() + "/" + __file__
    _again = [sys.executable, "-I", "-S", "-B", "-X", "pycache_prefix=" + (_sf_no_bytecode_paths()[0] if _SF_POSIX else (
        (_SF_OS.environ.get("TEMP") or ".").rstrip("\\/") + "\\" + f"sf-no-bytecode-{_SF_OS.getpid()}")), _sf_file, *sys.argv[1:]]
    if _SF_POSIX:
        _SF_OS.execv(sys.executable, _again)
    import subprocess  # not POSIX: the restart is a child process, started by the one module that can start it
    sys.exit(subprocess.call(_again))
if __name__ == "__main__":
    import os
    _uv_set = _uv_choosing(os.environ)
    if _uv_set:
        sys.stderr.write("REFUSED: " + ", ".join(_uv_set) + " IS SET, AND UV READ IT BEFORE THIS TOOL STARTED: IT CHOOSES WHERE THIS "
                         "TOOL'S OWN PACKAGES, ITS INDEX, ITS PYTHON OR ITS PROJECT COME FROM, AND `--no-config` DOES NOT STOP IT. "
                         "NOTHING WAS RUN. Unset it (`env -u " + " -u ".join(_uv_set) + " uv run --no-config " + sys.argv[0] + " ...`).\n")
        sys.exit(2)
    # uv's own configuration (A6-09). `uv run` reads a uv.toml, a pyproject.toml's [tool.uv] and a .python-version from the folder
    # it runs in and every folder above, and they choose this tool's interpreter and where its packages come from, before any
    # line here runs. When uv started this process without `--no-config` and such a file is at or above the repository or the
    # working folder, the tool refuses, saying so, before it imports a package. Read from /proc on Linux; elsewhere, uv's mark.
    def _uv_config_refusal():  # in the clean start: its pid, and so its parent, is the first start's on POSIX
        import re as _re
        try:
            _pp = os.getppid()
            _words = open(f"/proc/{_pp}/cmdline", "rb").read().decode(errors="replace").split("\0")
            _by_uv = os.path.basename(os.readlink(f"/proc/{_pp}/exe")) == "uv" or os.path.basename(_words[0]) == "uv"
        except OSError:  # no /proc (macOS): ask ps for the parent's command line; UV in the environment only when ps cannot say
            try:
                import subprocess as _sp
                _line = _sp.run(["/bin/ps", "-o", "command=", "-p", str(_pp)], capture_output=True, text=True, timeout=10).stdout.strip()
            except Exception:  # noqa: BLE001  ps missing or slow: fall back below
                _line = ""
            _words = _line.split()
            _by_uv = (os.path.basename(_words[0]) == "uv") if _words else bool(os.environ.get("UV"))
        if not _by_uv or "--no-config" in _words or os.environ.get("UV_NO_CONFIG", "").lower() in ("1", "true", "yes", "on"):
            return None
        found = []
        for _top in dict.fromkeys([os.getcwd(), os.path.dirname(os.path.abspath(__file__))]):
            _d = os.path.abspath(_top)
            while True:
                for _n in ("uv.toml", "pyproject.toml", ".python-version"):
                    _f = os.path.join(_d, _n)
                    if os.path.isfile(_f):
                        try:
                            _t = open(_f, encoding="utf-8", errors="replace").read(200000)
                        except OSError:
                            _t = "unreadable"
                        if (_n == "uv.toml" or (_n == "pyproject.toml" and _re.search(r"(?m)^\s*\[+\s*tool\.uv", _t))
                                or (_n == ".python-version" and not _re.fullmatch(r"\s*((cpython-)?3(\.\d+){0,2}\s*)+", _t))):
                            found.append(_f)
                if os.path.dirname(_d) == _d:
                    break
                _d = os.path.dirname(_d)
        return sorted(set(found)) or None
    _cfg = _uv_config_refusal()
    if _cfg:
        sys.stderr.write("REFUSED: A UV CONFIGURATION AT OR ABOVE THE REPOSITORY OR THE WORKING FOLDER (" + ", ".join(_cfg) + ") CHOSE WHERE "
                         "THIS TOOL'S OWN PACKAGES AND INTERPRETER CAME FROM, AND UV READ IT. NOTHING WAS RUN. Start the tool with "
                         "`uv run --no-config " + sys.argv[0] + " ...` (or UV_NO_CONFIG=1), or remove that file.\n")
        sys.exit(2)
if __name__ == "__main__":
    # The packages this tool declares, from the environment its interpreter belongs to, put on the import path by
    # hand and last: nothing in that folder is run at start-up.
    import os
    import sysconfig
    _env = os.path.dirname(os.path.dirname(os.path.abspath(sys.executable)))
    _lib = ([os.path.join(_env, "lib", f"python{sys.version_info.major}.{sys.version_info.minor}", "site-packages"),
             os.path.join(_env, "Lib", "site-packages")] if os.path.isfile(os.path.join(_env, "pyvenv.cfg"))
            else [sysconfig.get_paths()["purelib"], sysconfig.get_paths()["platlib"]])
    sys.path += [p for p in dict.fromkeys(_lib) if os.path.isdir(p) and p not in sys.path]
if __name__ == "__main__" and not sys.flags.safe_path and sys.path:
    # Run as a script, Python puts the script's own folder first on the import path, so a file beside the tool named
    # like a module it imports would be loaded in its place. `sys` is built in, so dropping the folder needs nothing
    # that could itself be shadowed.
    _own = __file__.replace("\\", "/").rpartition("/")[0]
    del sys.path[0]
    sys.path[:] = [p for p in sys.path if p != _own]

import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
import os as _os  # noqa: E402


class _SourceOnly(importlib.machinery.SourceFileLoader):
    """A module of this factory is loaded from its source text, compiled here, and never from cached bytecode beside it."""

    def get_code(self, fullname):
        return compile(self.get_data(self.path), self.path, "exec", dont_inherit=True)


def _source_spec(name, path):
    return importlib.util.spec_from_file_location(name, path, loader=_SourceOnly(name, str(path)))


def neighbour(name: str):
    """A tool of tools/ (the folder this file is in), loaded by its path, once: every tool that asks for it is given that
    one copy, so the exploring tool's study tool and the study tool are the same module, and a setting of it is one."""
    if name not in sys.modules:
        spec = _source_spec(name, _os.path.join(_os.path.dirname(_os.path.abspath(_start)), f"{name}.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def _part(name: str) -> None:
    """A part of this tool, tools/parts/<this file's name>/<name>.py, run from its source text in this tool's own globals at
    the place it stood in the file, so its names are the tool's and the tool's are its."""
    path = _os.path.join(_os.path.dirname(_os.path.abspath(_start)), "parts", _os.path.basename(__file__)[:-3], f"{name}.py")
    with open(path, encoding="utf-8") as f:
        code = compile(f.read(), path, "exec", dont_inherit=True)
    exec(code, globals())


def _selftests() -> dict:
    """This tool's self-test, tools/selftests/<this file's name>, run once from its source text in this tool's own globals,
    as it stood in the file before it was moved out; the globals are returned. A harness script has none here."""
    if not globals().get("_selftests_loaded"):
        path = _os.path.join(_os.path.dirname(_os.path.abspath(_start)), "selftests", _os.path.basename(__file__))
        with open(path, encoding="utf-8") as f:
            code = compile(f.read(), path, "exec", dont_inherit=True)
        globals()["_selftests_loaded"] = True
        exec(code, globals())
    return globals()


def __getattr__(name: str):
    """A name of this tool's self-test that another tool's self-test or an example asks for (the study tool's `_fresh`,
    for one) is there once the self-test is loaded; any other missing name is missing, as before."""
    if name.startswith("__") or globals().get("_selftests_loaded") or "_start" not in globals():
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    if not _os.path.isfile(_os.path.join(_os.path.dirname(_os.path.abspath(_start)), "selftests", _os.path.basename(__file__))):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    g = _selftests()
    if name not in g:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return g[name]



def _grouped_help(tool: str, intro: str, groups: list, said: dict) -> str:
    """A tool's `--help`, short: what it is, the usage, and one line for each command, grouped by who uses it (agents, people,
    workflows, maintainers). The full account of every command is the docstring at the top of the tool's file."""
    import textwrap
    out = [intro, "", f"Usage: {tool} <command> [options]   ({tool} <command> --help gives a command's options)", ""]
    for head, names in groups:
        out.append(head)
        for n in names:
            line = said.get(n.split(" ")[0], "")
            for cut in (": ", "; ", ". ", " ("):
                line = line.split(cut)[0]
            out += textwrap.wrap(line, 118, initial_indent=f"  {n:<38}", subsequent_indent=" " * 40) or [f"  {n}"]
        out.append("")
    out.append(f"The full account of each command, and of what the tool holds and refuses, is the docstring at the top of tools/{tool}.")
    return "\n".join(out)
