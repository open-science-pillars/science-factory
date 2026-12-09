"""The settings of the factory, in layers (factory version 0.52.0, the owner's decision 29), after Claude Code's model: where a
file lives says what it overrides and what it inherits. Highest first:

  floors         the factory's own rules (this file): nothing overrides them, and a stricter value from a layer below
                 still counts, so a floor is a bound (the result page's 120 words at least), or a value no layer may set
  group          the group's `group-settings.yaml` at the top of the study repository, or the `settings` block of a
                 `hub.yaml` there (not both); the group may fix a key (`fixed: [key, ...]`), and then no layer below sets it
  command line   `--set KEY=VALUE` on one command of the study tool
  study, personal  `factory/settings.local.yaml`, which git ignores: you, in this study only
  study          `factory/settings.yaml`, committed: the study's scientists
  you            `settings.yaml` in your own folder of the factory, `~/.science-factory/` (or the folder the environment
                 variable SCIENCE_FACTORY_HOME names): you, in every study
  default        the factory's default, where no layer sets a key

A single value is taken from the highest layer that sets it; a list merges, the highest layer's items first, each once.

Every setting that touches the science (`SCIENCE`: the usual values of the criteria and the method's settings) is frozen
into the study's record at the registration, with the layer that set it; after it the study reads the frozen values,
so a later change in any layer cannot move a registered study. The settings that touch only the writing (the result
page, the paper draft, the words for one scientist or a group) are read as they stand each time and are not frozen.

Not a command. A tool loads it from its source text by its path, as it loads any neighbour (`neighbour("settings")`, held in
tools/_start.py), and the registration binds it with every other file of tools/. It imports only the standard library at
its top; YAML is imported where it is read. `sf.py settings` prints the settings in force, and `--why KEY` the layer that set one.
"""
import difflib
import hashlib
import json
import os
import re
from pathlib import Path

# ---------------------------------------------------------------- the layers, highest first
LAYERS = ("floors", "group", "command line", "study, personal", "study", "you", "default")
SETTABLE = ("group", "command line", "study, personal", "study", "you")  # the layers a person writes, highest first
GROUP_FILE, HUB_FILE = "group-settings.yaml", "hub.yaml"
STUDY_FILE, PERSONAL_FILE = "settings.yaml", "settings.local.yaml"  # in factory/
HOME_VARIABLE, HOME_FOLDER = "SCIENCE_FACTORY_HOME", ".science-factory"
FIXED = "fixed"  # the group's list of keys no layer below may set

# ---------------------------------------------------------------- the keys
# The venues a paper draft is set for; common.VENUES holds what each means (the self-test holds the two to the same names).
VENUE_NAMES = ("plain", "agu", "erl")
GENRE_NAMES = ("trend-detection-letter",)  # the genres a paper draft is set for; common.GENRES holds what each means (0.54.0)
RESULT_PAGE_FLOOR = 120  # the fewest words a result page may be set to: the number, the standing and one caveat need about this many
AUDIENCES = ("one-scientist", "group")


def _whole(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _rate(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= float(v) <= 1


def _headings(v) -> bool:
    return isinstance(v, list) and all(isinstance(s, str) and s.strip() for s in v) and len(set(v)) == len(v)


DESIGN_NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")  # common.DESIGN_NAME; the self-test holds the two to the same pattern


def _designs(v) -> bool:
    names = [d.get("name") for d in v] if isinstance(v, list) and all(isinstance(d, dict) for d in v) else None
    return names is not None and all(isinstance(n, str) and DESIGN_NAME.match(n) for n in names) and len(set(names)) == len(names)


def _sample(v) -> bool:
    return v is None or (isinstance(v, str) and bool(v.strip()) and not v.startswith("/") and ".." not in v.split("/"))


# Each key: what it is (`science`, frozen at the registration; `writing`, read as it stands; `floor`, the factory's and no
# layer's), its default, the form a value takes (a test and its words), and its floor: a bound (`at least` or `at most` a
# number) that every layer's value must keep, or for a `floor` key the one value it has.
KEYS = {
    # the result page and the paper draft: the writing (moved from factory.yaml's `outputs` at 0.52.0)
    "outputs.result_page.words": {"kind": "writing", "default": 250, "form": (_whole, "a whole number"), "floor": ("at least", RESULT_PAGE_FLOOR),
                                  "means": "the result page's length in words, every line counted"},
    "outputs.result_page.figures": {"kind": "writing", "default": 1, "form": (_whole, "a whole number"), "floor": ("at least", 0),
                                    "means": "the most figures the result page shows"},
    "outputs.result_page.caveats": {"kind": "writing", "default": 3, "form": (_whole, "a whole number"), "floor": ("at least", 1),
                                    "means": "the most caveats the result page shows; the caveat that changes the conclusion is never dropped"},
    "outputs.result_page.sections": {"kind": "writing", "default": [], "list": True, "form": (_headings, "a list of headings, each words and each once"),
                                     "means": "headings of sections of your own, each written by the agent in plain words"},
    "outputs.paper_draft.after_sign_off": {"kind": "writing", "default": False, "form": (lambda v: isinstance(v, bool), "true or false"),
                                           "means": "whether the paper draft's fact sheet and outline are written once a finding is signed off"},
    "outputs.paper_draft.venue": {"kind": "writing", "default": "plain", "form": (lambda v: v in VENUE_NAMES, "one of " + ", ".join(VENUE_NAMES)),
                                  "means": "the LaTeX class and the lengths the paper draft is set for"},
    "outputs.paper_draft.genre": {"kind": "writing", "default": None,
                                  "form": (lambda v: v is None or v in GENRE_NAMES, "one of " + ", ".join(GENRE_NAMES) + ", or nothing"),
                                  "means": "the kind of paper: its usual figures, sections and lengths, a figure plan first, the process in the Supporting Information"},
    # factory version 0.59.0: whether the writer drafts the Introduction and the Discussion from the reading notes and how the results divide
    "outputs.paper_draft.draft_from_readings": {"kind": "writing", "default": True, "form": (lambda v: isinstance(v, bool), "true or false"),
                                                "means": "whether the writer drafts the Introduction and the Discussion from its reading notes, each marked as a "
                                                         "draft for the authors to rewrite; false leaves both to the scientist, with their evidence in the notes"},
    "outputs.paper_draft.writing_sample": {"kind": "writing", "default": None,
                                           "form": (_sample, "a path from the repository's top (no `..`, not absolute), or nothing"),
                                           "means": "a sample of your own writing, which the draft and the referee pass follow for voice"},
    "audience": {"kind": "writing", "default": None, "form": (lambda v: v is None or v in AUDIENCES, "one-scientist or group, or nothing"),
                 "means": "whose words the tools speak in: one-scientist says \"approved by you\" and no standings unless one fails; "
                          "nothing works it out from CODEOWNERS or a hub.yaml (moved from factory.yaml's `home.audience` at 0.52.0)"},
    # the usual values of the four criteria every decision rule meets on the simulation study: the science. The factory's own
    # values are the floors, so a group or a study may make them stricter and never looser.
    "criteria.false_confirm_at_edge_max": {"kind": "science", "default": 0.05, "form": (_rate, "a rate between 0 and 1"), "floor": ("at most", 0.05),
                                           "means": "the usual false-positive rate at the difference that matters, at most"},
    "criteria.false_refute_at_edge_max": {"kind": "science", "default": 0.05, "form": (_rate, "a rate between 0 and 1"), "floor": ("at most", 0.05),
                                          "means": "the usual false-negative rate at the difference that matters, at most"},
    "criteria.power_to_refute_when_false": {"kind": "science", "default": 0.80, "form": (_rate, "a rate between 0 and 1"), "floor": ("at least", 0.80),
                                            "means": "the usual power, at least"},
    "criteria.coverage_when_true": {"kind": "science", "default": 0.90, "form": (_rate, "a rate between 0 and 1"), "floor": ("at least", 0.90),
                                    "means": "the usual interval coverage, at least"},
    # factory version 0.61.0: the group's or the study's own study designs, each as a file of factory/designs/ is, with its `name`
    # (tools/common.py, `design_problems`, holds the form; here only its outline). A plan that names one is checked against it, and
    # the registration freezes that design with the plan; set only in a committed layer, so the machine that checks a request reads it too.
    "designs": {"kind": "design", "default": [], "list": True, "form": (lambda v: _designs(v), "a list of designs, each a mapping with its `name` (lower "
                                                                                       "case words joined by hyphens), each name once"),
                "means": "the group's or the study's own study designs (docs/TAILORING.md): a plan names one as `design`, and its registration "
                         "freezes it with the plan"},
    # the factory's own rules, shown so that a person sees what no setting moves
    "held_out.registered_before_unblinding": {"kind": "floor", "default": True,
                                              "means": "the plan is registered before its held-out data is unblinded"},
    "held_out.unblindings_per_test": {"kind": "floor", "default": 1, "means": "each test on held-out data is unblinded once"},
    "outputs.result_page.always_shows": {"kind": "floor", "default": ["the number with its interval", "the standing", "the caveat that changes the conclusion"],
                                         "means": "what the result page always holds, whatever its length"},
}
# The method's settings: named values a plan's commands read as `{method.NAME}` (a number, a word or true or false). Every one
# touches the science.
METHOD = "method"
METHOD_NAME = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
METHOD_FORM = "a number, a word, or true or false"
METHOD_MEANS = "a setting of the method, which a plan's command reads as {method.NAME}"
# The one list of what is frozen at the registration: the usual values of the criteria and every setting of the method.
SCIENCE = tuple(k for k, s in KEYS.items() if s["kind"] == "science") + (METHOD + ".*",)
WRITING = tuple(k for k, s in KEYS.items() if s["kind"] == "writing")


def is_method_key(key: str) -> bool:
    return key.startswith(METHOD + ".") and bool(METHOD_NAME.match(key[len(METHOD) + 1:]))


def is_science(key: str) -> bool:
    return is_method_key(key) or (KEYS.get(key) or {}).get("kind") == "science"


# ---------------------------------------------------------------- where the layers' files are
def home_folder() -> Path:
    """Your own folder of the factory: the one SCIENCE_FACTORY_HOME names, else ~/.science-factory."""
    given = os.environ.get(HOME_VARIABLE, "").strip()
    return Path(given).expanduser() if given else Path.home() / HOME_FOLDER


def files_of(factory) -> dict:
    """{layer: the file it is read from} for a factory folder (the study repository's factory/); the group's is one of two."""
    factory = Path(factory)
    top = factory.parent
    return {"group": top / GROUP_FILE, "group, in hub.yaml": top / HUB_FILE, "study, personal": factory / PERSONAL_FILE,
            "study": factory / STUDY_FILE, "you": home_folder() / "settings.yaml"}


# ---------------------------------------------------------------- reading one layer's file
def _load(text: str):
    """YAML with a key given twice refused."""
    import yaml

    class _Once(yaml.SafeLoader):
        pass

    def _mapping(loader, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in seen:
                raise yaml.YAMLError(f"the key `{key}` is given twice (line {key_node.start_mark.line + 1})")
            seen.add(key)
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    _Once.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)
    # true or false only as `true` or `false`: YAML 1.1 reads yes, no, on and off as true or false too, which would change a
    # method's word (`region: NO`) without a word said; here they stay words
    _Once.yaml_implicit_resolvers = {k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:bool"]
                                     for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
    _Once.add_implicit_resolver("tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF"))
    return yaml.load(text, Loader=_Once)


def known_keys() -> list:
    return sorted(KEYS)


def _branches() -> set:
    """The keys that hold other keys (`outputs`, `outputs.result_page`, ...), and `method`."""
    out = {METHOD}
    for k in KEYS:
        parts = k.split(".")
        out |= {".".join(parts[:i]) for i in range(1, len(parts))}
    return out


def nearest(key: str) -> str | None:
    """The known key nearest to one that is not known, to suggest in its place."""
    pool = known_keys() + [METHOD + ".NAME"]
    got = difflib.get_close_matches(key, pool, n=1, cutoff=0.6)
    if got:
        return got[0]
    last = key.split(".")[-1]
    got = difflib.get_close_matches(last, [k.split(".")[-1] for k in KEYS], n=1, cutoff=0.7)
    return next((k for k in KEYS if got and k.split(".")[-1] == got[0]), None)


def flatten(block, where: str = "") -> tuple:
    """({dotted key: value}, problems) from a nested mapping of settings. A key is known, or the method's (`method.NAME`);
    an unknown key is refused with the nearest known key."""
    out, problems, branches = {}, [], _branches()
    if not isinstance(block, dict):
        return {}, [f"`{where or 'the file'}` is a mapping of settings"]
    for k, v in block.items():
        key = f"{where}.{k}" if where else str(k)
        if key in KEYS:
            out[key] = v
        elif where == METHOD:
            if not METHOD_NAME.match(str(k)):
                problems.append(f"`{key}` is not a name for a setting of the method (lower case letters, digits and _, starting with a letter)")
            else:
                out[key] = v
        elif key in branches:
            if not isinstance(v, dict):
                problems.append(f"`{key}` holds settings, as a mapping (" + ", ".join(sorted(x for x in KEYS if x.startswith(key + "."))
                                                                                  or [METHOD + ".NAME"]) + ")")
            else:
                sub, more = flatten(v, key)
                out.update(sub)
                problems += more
        else:
            near = nearest(key)
            problems.append(f"`{key}` is not a setting" + (f"; did you mean `{near}`?" if near else "") + " (`sf.py settings` lists them all)")
    return out, problems


def value_problems(key: str, value) -> list:
    """Why a value of a key is not one the tools can follow, or breaks a floor, in words; [] when it is right."""
    if is_method_key(key):
        ok = value is not None and not isinstance(value, (dict, list)) and isinstance(value, (bool, int, float, str))
        return [] if ok and str(value).strip() else [f"`{key}` is {METHOD_FORM}"]
    spec = KEYS[key]
    if spec["kind"] == "floor":
        return [f"`{key}` is the factory's own rule, a floor ({spec['means']}): no setting moves it"]
    test, words = spec["form"]
    if not test(value):
        return [f"`{key}` is {words}: {spec['means']}"]
    floor = spec.get("floor")
    if floor and isinstance(value, (int, float)) and not isinstance(value, bool):
        side, bound = floor
        if (side == "at least" and value < bound) or (side == "at most" and value > bound):
            why = {"outputs.result_page.words": "the page always holds the number with its interval, the standing and the caveat that changes the conclusion",
                   "outputs.result_page.caveats": "the caveat that changes the conclusion is never dropped"}.get(
                key, "the factory's own value is the floor: a setting may make it stricter, never looser")
            return [f"`{key}` is {side} {bound:g} (the factory's floor; {why}); {value!r} is not"]
    return []


def read_layer(layer: str, path: Path, group_too: bool = False) -> dict:
    """One layer's file, read: {layer, file, values (dotted), fixed, problems, present}. A file that is not there is an empty layer."""
    out = {"layer": layer, "file": str(path), "values": {}, "fixed": [], "problems": [], "present": False}
    path = Path(path)
    if not path.is_file():
        return out
    out["present"] = True
    try:
        data = _load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        out["problems"].append(f"the {layer} layer, {path}: cannot be read ({e.__class__.__name__})")
        return out
    except Exception as e:  # yaml.YAMLError, imported where it is read
        out["problems"].append(f"the {layer} layer, {path}: does not parse ({' '.join(str(e).split())[:160]})")
        return out
    if path.name == HUB_FILE:
        data = (data or {}).get("settings") if isinstance(data, dict) else None
        if data is None:
            out["present"] = False
            return out
    data = {} if data is None else data
    got = block_values(data, f"the {layer} layer, {path}", group_too)
    out.update(values=got["values"], fixed=got["fixed"], problems=out["problems"] + got["problems"])
    return out


def block_values(data, name: str, group_too: bool = False) -> dict:
    """{values (dotted), fixed, problems} of one layer's mapping of settings, `name` saying where it was read; `fixed` is the
    group's alone."""
    out = {"values": {}, "fixed": [], "problems": []}
    if not isinstance(data, dict):
        out["problems"].append(f"{name} is a mapping of settings")
        return out
    data = dict(data)
    if FIXED in data:
        fixed = data.pop(FIXED)
        if not group_too:
            out["problems"].append(f"{name}: only the group fixes a key (`{FIXED}`), in {GROUP_FILE} or hub.yaml's `settings`")
        elif not isinstance(fixed, list) or not all(isinstance(k, str) for k in fixed):
            out["problems"].append(f"{name}: `{FIXED}` is a list of keys")
        else:
            for k in fixed:
                if k not in KEYS and not is_method_key(k):
                    near = nearest(k)
                    out["problems"].append(f"{name}: `{FIXED}` names `{k}`, which is not a setting" + (f"; did you mean `{near}`?" if near else ""))
                elif (KEYS.get(k) or {}).get("kind") == "floor":
                    out["problems"].append(f"{name}: `{FIXED}` names `{k}`, a floor, which nothing sets")
                else:
                    out["fixed"].append(k)
    values, problems = flatten(data)
    out["values"] = values
    out["problems"] += [f"{name}: {q}" for q in problems]
    for k, v in values.items():
        out["problems"] += [f"{name}: {q}" for q in value_problems(k, v)]
    return out


def parse_set(words) -> tuple:
    """({dotted key: value}, problems) from `--set KEY=VALUE` words; each value is read as YAML (300, true, [A, B], words)."""
    out, problems = {}, []
    for w in words or ():
        key, eq, raw = str(w).partition("=")
        key = key.strip()
        if not eq or not key:
            problems.append(f"`--set {w}` is KEY=VALUE, such as outputs.result_page.words=300")
            continue
        try:
            value = _load(raw) if raw.strip() else None
        except Exception:
            value = raw
        if key not in KEYS and not is_method_key(key):
            near = nearest(key)
            problems.append(f"`--set {key}`: `{key}` is not a setting" + (f"; did you mean `{near}`?" if near else ""))
            continue
        out[key] = value
        problems += [f"--set: {q}" for q in value_problems(key, value)]
    return out, problems


# ---------------------------------------------------------------- the layers together
def layers_of(factory, cli=()) -> list:
    """Every settable layer, read, highest first."""
    f = files_of(factory)
    group = read_layer("group", f["group"], group_too=True)
    in_hub = read_layer("group", f["group, in hub.yaml"], group_too=True)
    if group["present"] and in_hub["present"]:
        group["problems"].append(f"the group's settings are in {GROUP_FILE} and in hub.yaml's `settings` both: keep them in one")
    elif in_hub["present"]:
        group = in_hub
    values, problems = parse_set(cli)
    line = {"layer": "command line", "file": "--set", "values": values, "fixed": [], "problems": problems, "present": bool(cli)}
    return [group, line, read_layer("study, personal", f["study, personal"]), read_layer("study", f["study"]), read_layer("you", f["you"])]


def resolve(factory, cli=()) -> dict:
    """The settings in force for the study repository whose factory/ is `factory`, every layer read:
    {"keys": {key: {value, layer, file, kind, science, set_by: [{layer, file, value}], floor, fixed}}, "problems": [...], "layers": [...]}.
    A list is merged, highest layer first, each item once, and says which layer brought each item (`items`)."""
    layers = layers_of(factory, cli)
    problems = [q for L in layers for q in L["problems"]]
    fixed = set(layers[0]["fixed"])
    seen_method = sorted({k for L in layers for k in L["values"] if is_method_key(k)})
    out = {}
    for key in [*KEYS, *seen_method]:
        spec = KEYS.get(key) or {"kind": "science", "default": None, "means": METHOD_MEANS}
        set_by = [{"layer": L["layer"], "file": L["file"], "value": L["values"][key]} for L in layers if key in L["values"]]
        entry = {"kind": spec["kind"], "science": is_science(key), "means": spec["means"], "set_by": set_by,
                 "floor": (f"{spec['floor'][0]} {spec['floor'][1]:g}" if spec.get("floor") else None), "fixed": key in fixed}
        if spec["kind"] == "floor":
            entry.update(value=spec["default"], layer="floors", file="the factory (tools/settings.py)")
        elif spec.get("list"):
            items, value = [], []
            for s in set_by:
                for x in s["value"] if isinstance(s["value"], list) else []:
                    if x not in value:
                        value.append(x)
                        items.append({"item": x, "layer": s["layer"], "file": s["file"]})
            entry.update(value=value, layer=(set_by[0]["layer"] if set_by else "default"), file=(set_by[0]["file"] if set_by else None), items=items)
        elif set_by and key in BOUNDED and set_by[0]["layer"] == "group":
            # a usual criterion: the group's value is a bound for every layer below, as the floors are (factory version 0.52.0): a
            # lower layer may be stricter, and its value then counts; never looser
            group_value = set_by[0]["value"]
            lower = set_by[1:] if key not in fixed else []
            pick = lower[0] if lower else set_by[0]
            entry.update(value=pick["value"], layer=pick["layer"], file=pick["file"], group_bound=group_value)
            for s in lower:
                if not stricter_or_same(key, s["value"], group_value):
                    problems.append(f"{where_set(s)}: `{key}` is {KEYS[key]['floor'][0]} {group_value:g}, your group's value "
                                    f"({layers[0]['file']}), which a layer below may make stricter, never looser; {s['value']!r} is not")
        elif set_by:
            entry.update(value=set_by[0]["value"], layer=set_by[0]["layer"], file=set_by[0]["file"])
        else:
            entry.update(value=spec["default"], layer="default", file=None)
        if spec["kind"] == "design":  # factory version 0.61.0: a design shapes the plan check, so it is read alike on every machine
            for s in set_by:
                if s["layer"] not in COMMITTED:
                    problems.append(f"{where_set(s)}: `{key}` is set only in a committed layer ({GROUP_FILE} or hub.yaml's `settings` for the "
                                    f"group, factory/{STUDY_FILE} for the study): the machine that checks a request to register reads the same design")
            names = [d.get("name") for d in entry["value"] if isinstance(d, dict)]
            twice = sorted({n for n in names if names.count(n) > 1})
            if twice:
                problems.append(f"`{key}`: the group and the study both give a design named " + ", ".join(f"`{n}`" for n in twice)
                                + ": a name is given once")
        if key in fixed:
            for s in set_by:
                if s["layer"] != "group":
                    problems.append(f"{where_set(s)}: `{key}` is fixed by the group ({layers[0]['file']}), so no layer below it sets it, "
                                    "stricter or looser")
        out[key] = entry
    return {"keys": out, "problems": problems, "layers": [{k: L[k] for k in ("layer", "file", "present")} for L in layers]}


BOUNDED = tuple(k for k in KEYS if k.startswith("criteria."))  # the keys whose group value bounds the layers below it


def stricter_or_same(key: str, value, than) -> bool:
    """Is `value` of a usual criterion at least as strict as `than`?"""
    try:
        side = KEYS[key]["floor"][0]
        return float(value) <= float(than) if side == "at most" else float(value) >= float(than)
    except (TypeError, ValueError, KeyError):
        return False


def where_set(s: dict) -> str:
    return "--set" if s["file"] == "--set" else f"the {s['layer']} layer, {s['file']}"


def values_of(resolved: dict) -> dict:
    """{key: value} of the settings in force; refused (ValueError, with the problems in words) when a layer's file breaks the schema,
    a floor or a key the group fixed."""
    if resolved["problems"]:
        raise ValueError("the settings: " + "; ".join(resolved["problems"][:6]))
    return {k: e["value"] for k, e in resolved["keys"].items()}


# ---------------------------------------------------------------- frozen at the registration
def freeze(resolved: dict, method_names=None) -> dict:
    """What the registration writes into the record: the value in force of every setting that touches the science (the usual
    criteria, and the method's settings the plan's commands read, `method_names`; all of them when it is None), with the layer
    that set it, and the checksum of the values. Refused (ValueError) when the settings break a rule."""
    values = values_of(resolved)
    science = {k: values[k] for k in sorted(values) if is_science(k)
               and (method_names is None or not is_method_key(k) or k.split(".", 1)[1] in method_names)}
    return {"values": science, "layers": {k: resolved["keys"][k]["layer"] for k in science}, "sha256": sha_of(science)}


def sha_of(values: dict) -> str:
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


COMMITTED = ("group", "study")  # the layers a repository carries, so every machine that checks a request reads them too
ABOVE = {"you": ("group", "study"), "study, personal": ("group",), "command line": ("group",)}  # the committed layers above each other one


def carried_problems(carried, resolved: dict, method_names, full: bool) -> list:
    """Why the science settings a registration request carries are not ones to freeze, in words; [] when they are (factory version
    0.52.0). The request is written by an agent, and what it carries is held to the layers this machine has: every key known and its
    value within the floors and within the group's bound, its layer a layer, the checksum the values', the set of keys the one the plan
    reads; a value from a committed layer (the group, the study) or the default is the value that layer gives here; a value from a
    layer only the writing machine has (yours, the study's personal one, the command line) is set by no committed layer above it.
    With `full` (local mode, where the person's terminal reads every layer the agent's did) every value and layer is compared."""
    if not isinstance(carried, dict) or not isinstance(carried.get("values"), dict) or not isinstance(carried.get("layers"), dict):
        return ["the request carries no science settings (`settings` with values, layers and their checksum): write it again"]
    out, values, layers = [], carried["values"], carried["layers"]
    if set(values) != set(layers):
        out.append("the science settings it carries name a layer for some keys and not others")
    if carried.get("sha256") != sha_of(values):
        out.append("the checksum of the science settings it carries is not the checksum of their values: they were edited")
    want = {k for k in KEYS if is_science(k)} | {f"{METHOD}.{n}" for n in method_names or ()}
    if method_names is not None and set(values) - want:
        out.append("it carries science settings the plan does not read: " + ", ".join(f"`{k}`" for k in sorted(set(values) - want)))
    if method_names is not None and want - set(values):
        out.append("it does not carry science settings the plan reads: " + ", ".join(f"`{k}`" for k in sorted(want - set(values))))
    for k in sorted(values):
        v, L = values[k], layers.get(k)
        if not is_science(k):
            out.append(f"`{k}` is not a setting that touches the science")
            continue
        out += [f"it carries {q}" for q in value_problems(k, v)]
        if L not in SETTABLE + ("default",):
            out.append(f"it says `{k}` came from `{L}`, which is not a layer ({', '.join(SETTABLE + ('default',))})")
            continue
        here = resolved["keys"].get(k) or {}
        by = {s["layer"]: s["value"] for s in here.get("set_by", [])}
        if k in BOUNDED and "group" in by and not stricter_or_same(k, v, by["group"]):
            out.append(f"it carries `{k}` = {v!r}, looser than your group's value {by['group']!r}")
        if here.get("fixed") and L != "group":
            out.append(f"it carries `{k}` from {L}, and the group fixed it")
        if L in COMMITTED and by.get(L) != v:
            out.append(f"it says `{k}` = {v!r} came from the {L} layer, which here gives " + (repr(by[L]) if L in by else "nothing"))
        elif L == "default" and (any(c in by for c in COMMITTED) or v != (KEYS.get(k) or {}).get("default", object())):
            out.append(f"it says `{k}` = {v!r} is the default, and here it is " + shown(here.get("value")) + f" from {here.get('layer')}")
        elif L in ABOVE and any(c in by for c in ABOVE[L]) and not (k in BOUNDED and c_group_only(by, L) and stricter_or_same(k, v, by["group"])):
            out.append(f"it says `{k}` came from {L}, and a committed layer above it sets it here ("
                       + ", ".join(c for c in ABOVE[L] if c in by) + ")")
    if full and not out:
        mine = {"values": {k: e["value"] for k, e in resolved["keys"].items() if k in want},
                "layers": {k: e["layer"] for k, e in resolved["keys"].items() if k in want}}
        for k in sorted(set(mine["values"]) | set(values)):
            if layers.get(k) == "command line":
                continue  # `--set` on the command that wrote the request is not on this one
            if (mine["values"].get(k), mine["layers"].get(k)) != (values.get(k), layers.get(k)):
                out.append(f"`{k}` is carried as {shown(values.get(k))} from {layers.get(k)}, and the layers here give "
                           f"{shown(mine['values'].get(k))} from {mine['layers'].get(k)}")
    return out


def c_group_only(by: dict, layer: str) -> bool:
    """Only the group, of the committed layers above `layer`, sets the key (its value is then a bound a lower one may tighten)."""
    return all(c == "group" for c in ABOVE[layer] if c in by)


def in_force(resolved: dict, frozen: dict | None) -> dict:
    """The settings as a registered study reads them: every science setting as frozen (layer `frozen at the registration`, with
    the layer that set it then), and the writing as it stands now. Without a frozen record, the settings as they stand."""
    if not frozen:
        return resolved
    keys = {k: e for k, e in resolved["keys"].items() if not e["science"]}
    for k, v in (frozen.get("values") or {}).items():
        spec = KEYS.get(k) or {"kind": "science", "means": METHOD_MEANS}
        keys[k] = {"kind": spec["kind"], "science": True, "means": spec["means"], "value": v, "layer": "frozen at the registration",
                   "frozen_from": (frozen.get("layers") or {}).get(k), "file": None, "set_by": [], "floor": None, "fixed": False,
                   "now": resolved["keys"].get(k, {}).get("value")}
    replaced = [k for k in (frozen.get("values") or {})] + [k for k in resolved["keys"] if resolved["keys"][k]["science"]]
    kept = [q for q in resolved["problems"] if not any(f"`{k}`" in q for k in replaced)]  # a science key no longer read cannot block the study
    return {"keys": keys, "problems": kept, "layers": resolved["layers"], "frozen": True}


LAYER_WORDS = {"default": "the factory's usual value", "group": "your group's value", "study": "the study's value",
               "study, personal": "your value for this study", "you": "your own value", "command line": "the command line's value"}


def usual_label(entry: dict | None) -> str:
    """Whose a usual value is, in words, by the layer that set it (or set it at the registration)."""
    e = entry or {}
    layer = e.get("frozen_from") if e.get("layer") == "frozen at the registration" else e.get("layer")
    return LAYER_WORDS.get(layer or "default", "the usual value")


def outputs(values: dict) -> dict:
    """The settings of the final outputs in the shape the tools read: {result_page: {...}, paper_draft: {...}}."""
    out = {"result_page": {}, "paper_draft": {}}
    for k, v in values.items():
        parts = k.split(".")
        if parts[0] == "outputs" and parts[1] in out and parts[2] != "always_shows":
            out[parts[1]][parts[2]] = v
    return out


def usual_criteria(values: dict) -> dict:
    """{criterion: (op, value)}: the usual value of each required criterion, as the settings give it."""
    return {k.split(".", 1)[1]: ("<=" if KEYS[k]["floor"][0] == "at most" else ">=", float(values[k]))
            for k in KEYS if k.startswith("criteria.")}


def method_values(values: dict) -> dict:
    return {k.split(".", 1)[1]: v for k, v in values.items() if is_method_key(k)}


# ---------------------------------------------------------------- in words
def shown(v) -> str:
    if v is None:
        return "(nothing)"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)


def layer_words(e: dict) -> str:
    if e.get("layer") == "frozen at the registration":
        return f"frozen at the registration (set then by {e.get('frozen_from') or 'the default'})"
    return e["layer"] + (f" ({e['file']})" if e.get("file") and e["layer"] not in ("floors", "default") else "")


def listing(resolved: dict) -> list:
    """Every setting in force, one line each, in the order the keys are known: KEY = VALUE  (the layer)."""
    keys = resolved["keys"]
    width = max(len(k) for k in keys)
    lines = []
    for k in keys:
        e = keys[k]
        mark = " [frozen at the registration]" if e["science"] else ""
        value = [d.get("name") for d in e["value"] if isinstance(d, dict)] if e["kind"] == "design" else e["value"]
        lines.append(f"{k.ljust(width)} = {shown(value)}   ({e['layer']}{', fixed by the group' if e['fixed'] else ''}){mark if e['layer'] != 'frozen at the registration' else ''}")
    return lines


def why(resolved: dict, key: str) -> list:
    """The value in force of one key, the layer that set it, and every other layer that set it too, in words."""
    keys = resolved["keys"]
    if key not in keys:
        if is_method_key(key):
            return [f"{key} is not set in any layer: a plan's command that reads {{{key}}} is refused"]
        near = nearest(key)
        raise ValueError(f"`{key}` is not a setting" + (f"; did you mean `{near}`?" if near else "") + " (`sf.py settings` lists them all)")
    e = keys[key]
    value = [d.get("name") for d in e["value"] if isinstance(d, dict)] if e["kind"] == "design" else e["value"]  # names, not bodies (0.61.0)
    out = [f"{key} = {shown(value)}", f"  set by: {layer_words(e)}", f"  means: {e['means']}"]
    if e.get("items"):
        out += [f"  item {shown(i['item'].get('name') if isinstance(i['item'], dict) else i['item'])}: from {i['layer']}" for i in e["items"]]
    # every other layer that set it (the one in force is not among them): under a group's bound the value in force may come from a
    # layer below the group, stricter, and the group's own value is then the bound it keeps, not a value it overrides
    for s in [s for s in e.get("set_by", []) if s["layer"] != e["layer"]] if not e.get("items") else []:
        if s["layer"] == "group" and "group_bound" in e:
            out.append(f"  also set by group ({s['file']}) to {shown(s['value'])}, the group's bound, which the value in force "
                       "keeps (a layer below may make it stricter, never looser)")
        else:
            out.append(f"  also set by {s['layer']} ({s['file']}) to {shown(s['value'])}, which the layer above overrides")
    if e.get("floor"):
        out.append(f"  floor: {e['floor']} (the factory's own value; a stricter one from any layer counts, a looser one is refused)")
    if e["kind"] == "floor":
        out.append("  a floor: the factory's own rule, which no layer sets")
    if e.get("fixed"):
        out.append("  fixed by the group: no layer below the group sets it")
    if e["kind"] == "design":
        out.append("  a study's design: read by the plan that names it, and frozen with that plan at its registration")
    elif e["science"]:
        out.append("  touches the science: frozen into the study's record at the registration, with its layer" if e["layer"] != "frozen at the registration"
                   else f"  touches the science: frozen at this study's registration; as the layers stand now it would be {shown(e.get('now'))}")
    else:
        out.append("  touches only the writing: read as it stands, never frozen")
    return out


def as_json(resolved: dict) -> dict:
    return {"schema": "science-factory/settings/v1", "layers": list(LAYERS), "files": resolved["layers"], "frozen": bool(resolved.get("frozen")),
            "science": list(SCIENCE), "keys": resolved["keys"], "problems": resolved["problems"]}
