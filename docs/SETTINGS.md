# The settings

*A reference for scientists, agents and maintainers (factory version 0.52.0). A scientist starts with "Your settings" in [FOR-SCIENTISTS.md](FOR-SCIENTISTS.md#your-settings). It uses the one vocabulary of [the words](WORDS.md).*

The factory's settings come in layers, as Claude Code's do: where a file lives says what it overrides. `tools/settings.py` resolves them, every tool reads its settings through it, and the validator holds each layer's file to one schema. Highest first:

| Layer | File | Who sets it | For example |
|---|---|---|---|
| **Floors** | the factory itself (`tools/settings.py`) | the factory's maintainers | a result page of 120 words at least, one caveat at least, the usual criteria no looser than the factory's, one unblinding of each test, the plan registered before the unblinding |
| **Group** | `group-settings.yaml` at the study repository's top, or the `settings` block of a `hub.yaml` there (not both) | the group's maintainers | the group's venue, stricter usual criteria; `fixed: [key, ...]` keeps a key from every layer below |
| **Command line** | `--set KEY=VALUE` on one `sf.py` command | you, for one command | `--set outputs.paper_draft.venue=erl` |
| **Study, personal** | `factory/settings.local.yaml`, which git ignores | you, in this study only | a writing sample to try |
| **Study** | `factory/settings.yaml`, committed | the study's scientists | the venue, sections of your own, the method's settings |
| **You** | `~/.science-factory/settings.yaml` (or the folder `SCIENCE_FACTORY_HOME` names) | you, for every study | your usual venue, your writing sample |

A single value comes from the highest layer that sets it, and otherwise the factory's default holds. A list (`outputs.result_page.sections`) merges: the highest layer's items first, each once. A floor is a bound: a stricter value from any layer counts, a looser one is refused, and a floor's own key is set by no layer. The shipped `factory/settings.yaml` leaves every key as a comment at its default, because a key set there wins over yours for everyone in the study.

## The keys

| Key | Default | Touches |
|---|---|---|
| `outputs.result_page.words`, `figures`, `caveats`, `sections` | 250, 1, 3, none | the writing |
| `outputs.paper_draft.after_sign_off`, `venue`, `writing_sample` | false, plain, none | the writing |
| `audience` (one-scientist or group) | worked out from CODEOWNERS or `hub.yaml` | the writing |
| `criteria.false_confirm_at_edge_max`, `criteria.false_refute_at_edge_max` | 0.05 each, and no looser | the science |
| `criteria.power_to_refute_when_false`, `criteria.coverage_when_true` | 0.80 and 0.90, and no looser | the science |
| `method.NAME`: a number, a word, or true or false, read by a plan's command as `{method.NAME}` | none | the science |

The usual values of the criteria are shown beside a plan's own at the registration and in the finding, and a rule added after the criteria were fixed is held to them. A method's setting a command reads is bound with the code the tests ran on, so changing it before the registration means running the tests again.

## Frozen at the registration

`SCIENCE` in `tools/settings.py` is the one list of what touches the science: `criteria.*` and `method.*`. At the registration the value in force of each, with the layer that set it, is written into the study's record (`settings` in `registration.recorded`); the request to register the plan carries them, shows them to the person who approves, and is read from the request on the machine that checks it or records the merge. After the registration the study reads the frozen values, so a later change in any layer cannot move a registered study. The writing (`outputs.*`, `audience`) is not frozen: the result page and the paper draft follow the settings as they stand when they are written. Neither `settings.yaml` nor `settings.local.yaml` is bound with the factory's definition.

## The commands

`uv run tools/sf.py settings` lists every setting in force with its layer; `--why KEY` gives one key's value, the layer that set it, every layer it overrides, its floor and whether it is frozen; `--json` gives all of it; with `--study`, a registered study's science settings as its registration froze them. `uv run tools/check_factory.py` refuses an unknown key (naming the nearest known one), a key the group fixed set below it, and a value past a floor, in every layer's file; `hub.py check` holds `hub.yaml`'s `settings` to the same schema. What is enforced is rows 1.93 to 1.96 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md).
