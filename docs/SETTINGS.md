# The settings

*A reference for scientists, agents and maintainers (since factory version 0.52.0; checked against 0.59.0). A scientist starts with "Your settings" in [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md#your-settings). It uses the one vocabulary of [the words](WORDS.md).*

The factory's settings come in layers, as Claude Code's do: where a file lives says what it overrides. `tools/settings.py` resolves them, every tool reads its settings through it, and the validator holds each layer's file to one schema. Highest first:

| Layer | File | Who sets it | For example |
|---|---|---|---|
| **Floors** | the factory itself (`tools/settings.py`) | the factory's maintainers | a result page of 120 words at least, one caveat at least, the usual criteria no looser than the factory's, one unblinding of each test, the plan registered before the unblinding |
| **Group** | `group-settings.yaml` at the study repository's top, or the `settings` block of a `hub.yaml` there (not both) | the group's maintainers | the group's venue; stricter usual criteria, which bind its studies; `fixed: [key, ...]` keeps a key from every layer below |
| **Command line** | `--set KEY=VALUE` on one `sf.py` command | you, for one command | `--set outputs.paper_draft.venue=erl` |
| **Study, personal** | `factory/settings.local.yaml`, which git ignores | you, in this study only | a writing sample to try |
| **Study** | `factory/settings.yaml`, committed | the study's scientists | the venue, sections of your own, the method's settings |
| **You** | `~/.science-factory/settings.yaml` (or the folder `SCIENCE_FACTORY_HOME` names) | you, for every study | your usual venue, your writing sample |

A single value comes from the highest layer that sets it, and otherwise the factory's default holds; a value set to nothing (`writing_sample: null`) counts as set, so it hides a lower layer's. A list (`outputs.result_page.sections`) merges: the highest layer's items first, each once. A floor is a bound: a stricter value from any layer counts, a looser one is refused, and a floor's own key is set by no layer. The group's usual criteria are bounds in the same way: a study, you or a plan may be stricter, and the stricter value counts; never looser. A key the group lists under `fixed` is changed by no layer below, stricter or looser. The shipped `factory/settings.yaml` leaves every key as a comment at its default, because a key set there wins over yours for everyone in the study.

## The keys

| Key | Default | Touches |
|---|---|---|
| `outputs.result_page.words`, `figures`, `caveats`, `sections` | 250, 1, 3, none | the writing |
| `outputs.paper_draft.after_sign_off`, `venue`, `genre`, `writing_sample` | false, plain, none, none | the writing |
| `outputs.paper_draft.draft_from_readings` | true | the writing: whether the writer drafts the Introduction and the Discussion from its reading notes, each marked as a draft for you to rewrite and flagged until you edit it or say it stands; `false` leaves both to you, with their evidence in the notes for the authors. A group may fix it ([the writer](WRITER.md)) |
| `audience` (one-scientist or group) | worked out from CODEOWNERS or `hub.yaml` | the writing |
| `criteria.false_confirm_at_edge_max`, `criteria.false_refute_at_edge_max` | 0.05 each, and no looser | the science |
| `criteria.power_to_refute_when_false`, `criteria.coverage_when_true` | 0.80 and 0.90, and no looser | the science |
| `method.NAME`: a number, a word, or true or false, read by a plan's command as `{method.NAME}` | none | the science |
| `designs`: a list of the group's or the study's own study designs, each with its `name` ([tailoring](TAILORING.md#your-studys-design)); set only in the group's layer or the study's | none | a plan that names one; frozen with that plan at its registration (0.61.0) |

The usual values of the criteria (the usual pass marks of the simulation study) are shown beside a plan's own at the registration and in the finding, named by whose they are: the factory's usual value, your group's value, the study's value, your own value. A rule added after the criteria were fixed is held to them. A plan whose own criteria are looser than its group's values is refused at its tests and at the registration; looser than the factory's alone it is shown, not refused, as before. A method's setting a command reads is bound with the code the tests ran on, and so is a file it names (`{study}/{method.config}`), so changing either before the registration means running the tests again. The versions of the method's libraries are bound with the code and the uv environments, not here.

## Frozen at the registration

`SCIENCE` in `tools/settings.py` is the one list of what touches the science: `criteria.*` and `method.*` (the names a plan's commands read). At the registration the value in force of each, with the layer that set it, is written into the study's record (`settings` in `registration.recorded`). The request to register the plan carries them and shows them to the person who approves.

The machine that checks the request or records its merge does not have your layer or the study's personal one, so it reads the values from the request, and holds them to what it has: the words EVIDENCE.md shows, the floors and the group's bounds, the layer each names (a committed layer must give that value; a layer only the writing machine has must not be overridden by a committed one above it), and the keys the plan reads. In local mode, where your terminal reads every layer the agent's did, every value is compared. After the registration the study reads the frozen values, so a later change in any layer cannot move a registered study, and a problem in a science key no longer read does not block it. The writing (`outputs.*`, `audience`) is not frozen: the result page and the paper draft follow the settings as they stand when they are written. Neither `settings.yaml` nor `settings.local.yaml` is bound with the factory's definition.

A study registered before factory version 0.52.0 froze nothing: its status says so, and its usual criteria are read from the layers as they stand. Nothing is released, so nothing is migrated.

## The commands

`uv run tools/sf.py settings` lists every setting in force with its layer; `--why KEY` gives one key's value, the layer that set it, every layer it overrides, its floor and whether it is frozen; `--json` gives all of it; with `--study`, a registered study's science settings as its registration froze them. A `--set` of a frozen setting is noted as changing nothing, and a key given twice as the last counting. `uv run tools/check_factory.py` refuses an unknown key (naming the nearest known one), a key the group fixed set below it, and a value past a floor or a group's bound, in every layer's file, naming the layer and the file; it says which file of yours it read, since another machine reads its own. `hub.py check` holds `hub.yaml`'s `settings` to the same schema. In a member repository the group's file is a copy: nothing compares it with the hub's. In a method's value only `true` and `false` are true or false; yes, no, on and off stay words. What is enforced is rows 1.93 to 1.96 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).
