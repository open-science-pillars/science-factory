# Part of tools/sf.py: the forecast design (factory version 0.62.0). Not a tool and not a module of its own: sf.py runs this file from its
# source text in its own globals at the place it stood (`_part("forecast")`), so every name here is the tool's.
#
# The design itself is data (factory/designs/forecast.yaml): the parts a plan of it states and the cases its simulation study names. What
# it needs beyond presence and form is here, keyed on the design's name. A forecast is issued at its registration and scored when its
# observations exist: the plan check holds what does not move with the calendar (the two shapes, the forecast file bound with the code,
# a scoring date after the held-out window, and for one prediction the forecast and its baseline as rivals with ranges); the registration
# refuses a hindcast (a held-out window that has begun) and binds the forecast file by checksum, the scoring date and the day of issue;
# the unblinding, which is the scoring, is refused before the scoring date and when the forecast file is not the one issued; status and
# the waiting list say the study waits on the calendar, and until when; the result page says how the observation fell and, for one
# prediction, that one forecast cannot show skill. The day is `_today()` (UTC), which only the self-test moves: no command takes a date.

FORECAST = "forecast"  # the design's name, as factory/designs/forecast.yaml names it by its path
FORECAST_SHAPES = {"one prediction": "one prediction with its interval", "a set": "a set of forecasts scored by a skill score"}
FORECAST_RIVALS = ("forecast", "baseline")  # one prediction: the plan's rivals with these ids carry the forecast's interval and the baseline's
FORECAST_LINE = "**The forecast.**"  # the tool's line on the result page
ONE_CANNOT_SHOW_SKILL = ("One forecast cannot show skill: one observation inside an interval says this forecast was not wrong this once, "
                         "not that it beats its baseline; a set of forecasts scored against the baseline can")
REVISED = ("a forecast revised after its issue is a new study, whose plan cites this one; put back the file as issued to score this one")
LATER_PERIOD = ("A forecast is issued before any of its period has begun; data that may exist already is a later-period test: a plan with "
                "no `design: forecast` and held-out data proposed as a later period (`tools/held_out.py propose --kind later-period`)")


def forecast_design(plan, study=None) -> dict | None:
    """The forecast design when the plan names it (as registered, for a registered plan); None for any other plan, or one whose design
    cannot be read (the plan check says why)."""
    try:
        d = design_of_plan(plan, study)
    except Refused:
        return None
    return d if d and d["name"] == FORECAST else None


def forecast_shape(plan) -> str | None:
    v = stated_parts(plan).get("shape")
    s = " ".join(str(v).casefold().split()).rstrip(".") if isinstance(v, str) else None
    return s if s in FORECAST_SHAPES else None


def scoring_date_of(plan) -> dt.date | None:
    v = stated_parts(plan).get("scoring_date")
    try:
        return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v).strip())
    except ValueError:
        return None


def forecast_file_of(study, plan) -> Path | None:
    """The forecast file the plan names, resolved from the study directory; None when it names none."""
    v = stated_parts(plan).get("forecast_file")
    return study.word(v.strip(), plan).resolve() if isinstance(v, str) and v.strip() and study is not None else None


def held_out_windows(plan) -> list:
    """Each held-out test's window, as dates: [(test, start, end)]; a window that cannot be read is left out (the plan check says why)."""
    out = []
    for t in HELD_OUT_TESTS:
        spec = (plan.get("tests") or {}).get(t)
        if isinstance(spec, dict):
            try:
                w = window_for(plan, spec)
            except (KeyError, TypeError, AttributeError):
                w = None
            if w:
                out.append((t, dt.date.fromisoformat(w["start"]), dt.date.fromisoformat(w["end"])))
    return out


def forecast_plan_problems(plan: dict, study=None) -> list:
    """The plan check of a forecast beyond its parts' presence and form, none of it hanging on the day: the shape one of two; the forecast
    file inside the study and bound with the code; the scoring date after every held-out window; for one prediction, the forecast and its
    baseline as rivals with ranges of the same estimate. Empty for a plan of another design or none."""
    if not forecast_design(plan, study):
        return []
    p, parts = [], stated_parts(plan)
    if isinstance(parts.get("shape"), str) and not forecast_shape(plan):
        p.append("`design_parts.shape`: `one prediction` (one forecast with its interval) or `a set` (forecasts scored by a skill score "
                 "against the baseline)")
    f = forecast_file_of(study, plan)
    if f is not None:
        bound = {study.word(k, plan).resolve() for k in study.code_hashes(plan) if not k.startswith("(")}
        if not f.is_relative_to(study.d.resolve()):
            p.append("`design_parts.forecast_file`: a file inside the study, where the registration binds it and the scoring reads it")
        elif not f.is_file():
            p.append(f"`design_parts.forecast_file`: `{parts['forecast_file']}` is not a file; the forecast is written before it is registered")
        elif f not in bound:
            p.append(f"`design_parts.forecast_file`: `{parts['forecast_file']}` is not bound with the code: name it in `code` or in the held-out "
                     "test's command, so the registration binds it by checksum and the scoring reads the forecast as issued")
    when = scoring_date_of(plan)
    if when is not None:
        for t, _start, end in held_out_windows(plan):
            if when <= end:
                p.append(f"`design_parts.scoring_date`: {when} is not after the end of the window of `{t}` ({end}); a forecast is scored "
                         "once every day it forecasts has been observed")
    if forecast_shape(plan) == "one prediction":
        rs = {r.get("id"): r for r in rivals_of(plan)}
        missing = [i for i in FORECAST_RIVALS if not (i in rs and range_of(rs[i]))]
        if missing:
            p.append("`rivals`: one prediction is read against its interval and its baseline's, so the plan names the rivals `forecast` and "
                     "`baseline`, each with `predicts: {of, between}` (the forecast's interval as issued, and the baseline's); missing or "
                     "without a range: " + ", ".join(f"`{m}`" for m in missing))
        elif (rs["forecast"]["predicts"].get("of")) != (rs["baseline"]["predicts"].get("of")):
            p.append("`rivals`: the forecast and its baseline predict the same estimate (`of`)")
    return p


def scoring_script_pins(study, plan) -> list:
    """The held-out tests' scripts run by `uv run` whose inline dependencies are not fixed in time: a forecast may wait years, and uv
    resolves an unpinned dependency when the script runs."""
    out = []
    for t in HELD_OUT_TESTS:
        spec = (plan.get("tests") or {}).get(t)
        if not isinstance(spec, dict) or not isinstance(spec.get("command"), list):
            continue
        launcher, script = launch(spec["command"])
        if launcher != "uv run" or not script:
            continue
        try:
            text = study.word(script, plan).read_text(errors="replace")
        except OSError:
            continue
        if "# /// script" in text and "exclude-newer" not in text:
            out.append(script)
    return out


def forecast_notes(plan: dict, study=None, today=None) -> list:
    """What `check-plan` says of a forecast beside its verdict, before the registration: a held-out window that has begun, which the
    registration will refuse as a hindcast, and a scoring script whose dependencies uv would resolve on the day of scoring."""
    if not forecast_design(plan, study) or (study is not None and study.last("registration.recorded")):
        return []
    today = today or _today()
    out = [f"note: the window of `{t}` starts on {start}, on or before today ({today}): the registration will refuse it as a hindcast. "
           + LATER_PERIOD for t, start, _end in held_out_windows(plan) if start <= today]
    out += [f"note: a forecast may wait years for its scoring, and `{s}` lists inline dependencies uv resolves when it runs: pin each "
            "(`==`) or give its `# /// script` block `[tool.uv] exclude-newer` set to the day of issue, so the scoring runs what was registered"
            for s in scoring_script_pins(study, plan)] if study is not None else []
    return out


def forecast_at_registration(study, plan: dict, today=None) -> dict | None:
    """What the registration (and the request to register) binds of a forecast, after refusing a hindcast: the forecast file by checksum,
    the shape, the scoring date and the day of issue. None for a plan of another design."""
    if not forecast_design(plan, study):
        return None
    today = today or _today()
    begun = [(t, start) for t, start, _end in held_out_windows(plan) if start <= today]
    if begun:
        raise Refused("a hindcast is not a forecast: " + "; ".join(f"the window of `{t}` starts on {s}" for t, s in begun)
                      + f", on or before today ({today}), so data of it may exist already. " + LATER_PERIOD + ". Nothing was recorded")
    f = forecast_file_of(study, plan)
    return {"file": str(stated_parts(plan).get("forecast_file")).strip(), "sha256": sha_file(f) if f else None, "shape": forecast_shape(plan),
            "scoring_date": str(scoring_date_of(plan)), "issued": str(today)}


def registered_forecast(study) -> dict | None:
    reg = study.last("registration.recorded")
    v = (reg or {}).get("data", {}).get("forecast")
    return v if isinstance(v, dict) else None


def forecast_changed(study, plan) -> str | None:
    """Why the forecast file is not the one issued at the registration, in words; None when it is (or nothing was issued)."""
    bound = registered_forecast(study)
    if not bound:
        return None
    f = forecast_file_of(study, plan)
    now_ = sha_file(f) if f and f.is_file() else None
    if now_ == bound.get("sha256"):
        return None
    reg = study.last("registration.recorded")
    return (f"the forecast file `{bound['file']}` is not the one issued at the registration of {study.d.name} on {bound.get('issued')} "
            f"(sha256 {str(bound.get('sha256'))[:16]}; here {'it is missing' if now_ is None else 'sha256 ' + now_[:16]}): " + REVISED
            + f" (its registration is log event {reg['seq']})")


def forecast_waiting(study, plan, today=None) -> str | None:
    """The sentence of a registered forecast whose scoring date has not come: it waits on the calendar, not on a person; None otherwise."""
    bound = registered_forecast(study)
    if not bound or not bound.get("scoring_date"):
        return None
    today = today or _today()
    when = dt.date.fromisoformat(bound["scoring_date"])
    if today >= when:
        return None
    return (f"waiting on the calendar, not on a person: the forecast issued on {bound.get('issued')} is scored on or after {when} "
            f"({(when - today).days} day(s) from today, {today}, in UTC)")


def refuse_early_scoring(study, plan, today=None) -> None:
    """At the unblinding, which scores the forecast: refused, with nothing used up, when the forecast file is not the one issued or the
    scoring date has not come."""
    changed = forecast_changed(study, plan)
    if changed:
        raise Refused(changed[0].upper() + changed[1:] + ". Nothing was unblinded and the unblinding is not used up")
    waiting = forecast_waiting(study, plan, today)
    if waiting:
        raise Refused(f"the forecast is not scored yet, {waiting}. Nothing was unblinded and the unblinding is not used up")


def forecast_status(study, today=None) -> dict:
    """For `status`: a registered forecast's day of issue and scoring date, and, before the scoring, that it waits on the calendar; a
    changed forecast file said in words."""
    bound = registered_forecast(study)
    if not bound:
        return {}
    try:
        plan = study.plan()
    except (OSError, ValueError, Refused, yaml.YAMLError):
        return {}
    out = {"forecast": {"issued": bound.get("issued"), "scoring_date": bound.get("scoring_date"), "shape": bound.get("shape")}}
    if not any(e["kind"] == "unblinding.started" for e in study.events()):
        waiting = forecast_waiting(study, plan, today)
        if waiting:
            out.update(waits_on="the calendar", waits_until=bound["scoring_date"], waiting=waiting)
        changed = forecast_changed(study, plan)
        if changed:
            out["forecast_changed"] = changed
    return out


def forecast_in_words(plan: dict, got: dict, study=None) -> list:
    """The request's lines on a forecast: what is bound now, the moment of issue, and when it is scored; nothing for another plan."""
    f = got.get("forecast") if isinstance(got, dict) else None
    if not f:
        return []
    shape = FORECAST_SHAPES.get(f.get("shape"), str(f.get("shape")))
    out = ["", f"**The forecast is issued at this registration** ({shape}): `{f['file']}` is bound by its checksum (sha256 {str(f['sha256'])[:16]}) "
               f"with the code. It is scored on or after {f['scoring_date']}; until then the study waits on the calendar, and an unblinding "
               "before that day is refused. A forecast revised after its issue is a new study that cites this one."]
    if f.get("shape") == "one prediction":
        out += ["", ONE_CANNOT_SHOW_SKILL + "."]
    return out


def forecast_reading(study, plan: dict, ev: list) -> dict | None:
    """One prediction, after the scoring: the estimate the forecast and its baseline predict, as the output record gives it, and whether it
    fell inside each one's range; None for a set or before the scoring."""
    bound = registered_forecast(study)
    if not bound or bound.get("shape") != "one prediction":
        return None
    finished = [e for e in ev if e["kind"] == "unblinding.finished"]
    rs = {r.get("id"): r for r in rivals_of(plan)}
    if not finished or not all(i in rs and range_of(rs[i]) for i in FORECAST_RIVALS):
        return None
    t = rival_target(plan, rs["forecast"]["predicts"].get("of"))
    try:
        rec = json.loads((study.d / finished[-1]["data"]["output_record"]).read_text())
        value = float(dig(rec, t["estimate"]))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not math.isfinite(value):
        return None
    out = {"value": value, "units": t["units"], "of": t["name"]}
    for i in FORECAST_RIVALS:
        lo, hi = range_of(rs[i])
        out[i] = {"range": [lo, hi], "inside": lo <= value <= hi}
    return out


def forecast_page_lines(study, plan: dict, ev: list) -> list:
    """The result page's line on a forecast, the tool's own: when it was issued and scored, against what; for one prediction how the
    observation fell against the forecast's interval and the baseline's, and that one forecast cannot show skill. None for another plan."""
    bound = registered_forecast(study)
    if not bound:
        return []
    base = " ".join(str(stated_parts(plan).get("baseline") or "its baseline").split()).rstrip(".")
    line = (f"{FORECAST_LINE} Issued on {bound.get('issued')}, at its registration, and scored on or after {bound.get('scoring_date')}, "
            f"against {base[0].lower() + base[1:]}.")
    r = forecast_reading(study, plan, ev)
    if r:
        def fell(k, whose):
            lo, hi = r[k]["range"]
            return f"{'inside' if r[k]['inside'] else 'outside'} {whose} interval ({shown_number(lo)} to {shown_number(hi)})"
        line += (f" The observation, {shown_number(r['value'])} {r['units']}, fell {fell('forecast', "the forecast's")} and "
                 f"{fell('baseline', "the baseline's")}.").replace("  ", " ")
    if bound.get("shape") == "one prediction":
        line += " " + ONE_CANNOT_SHOW_SKILL + "."
    return [line, ""]


def forecast_facts(study, plan: dict, ev: list) -> dict | str:
    """The fact sheet's forecast: the day of issue, the scoring date, the shape, how the observation fell, and for one prediction that it
    cannot show skill, which the paper may repeat and never strengthen."""
    bound = registered_forecast(study)
    if not bound:
        return "not a forecast"
    r = forecast_reading(study, plan, ev)
    return {"issued": bound.get("issued"), "scoring_date": bound.get("scoring_date"), "shape": FORECAST_SHAPES.get(bound.get("shape")),
            "baseline": " ".join(str(stated_parts(plan).get("baseline") or "").split()) or None,
            **({"observation": r["value"], "inside_the_forecast_interval": r["forecast"]["inside"],
                "inside_the_baseline_interval": r["baseline"]["inside"]} if r else {}),
            **({"one_forecast": ONE_CANNOT_SHOW_SKILL} if bound.get("shape") == "one prediction" else {})}
