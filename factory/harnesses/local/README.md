# The local harness: a science factory on one machine

For a scientist who works alone, on one machine (Linux or a Mac), with no platform. The steers (the decision, the acceptance of drafts) are told to the agent, as everywhere. The acts that unblind or use up held-out data or sign a finding (the registration, the retry, the sign-off) are made by you, in a terminal of your own, and kept in a ledger the agent's sandbox can read and never write. The guarantee is the sandbox, not a ceremony: the act command refuses unless it can write the ledger, so an act that is there was made outside the agent's sandbox.

## Set up once

1. In `factory/factory.yaml`, the `procedure.platform` block says `harness: local` and nothing else, and each act in `acts_by_people` says `route: local` (the registration with `unblinding_needs: approved-on-this-machine`). Record the change (`sf.py log-change`).
2. Render the Claude Code files: `uv run factory/harnesses/claude-code/render.py`. In local mode it also writes `.claude/settings.json`, which denies the agent writes to `acts/` (its file tools, and its shell through Claude Code's own sandbox).
3. Start every agent session through the launcher, which denies the ledger's folder to the session and all it starts, by the kernel where this machine has a backend: `uv run factory/harnesses/local/sandboxed.py -- claude`.
4. Run the settings check: `uv run tools/doctor.py --repo .`. It says whether the kernel backend is here, whether the ledger's folder is yours and not writable by others, and whether the settings are rendered: that `.claude/settings.json` holds everything `harness.yaml` gives, beside `render.py`'s denial of the acts' commands.

## An act

The agent writes the request (`sf.py request-registration`, `request-sign-off`, `request-retry`) and tells you. If it is yours, run one short command in your own terminal, in the repository, not in the agent's session:

```
uv run tools/sf.py register          # the registration
uv run tools/sf.py sign-off             # the sign-off, or the decision not to sign that the request asks for
uv run tools/sf.py retry-unblinding    # the retry of an unblinding whose fetch failed and read nothing
```

Each finds the request that waits (several are listed by number, and you pick one), shows its summary, says the name it records you under (git's `user.email`, else `user.name`; `--by human:<id>` to say another) and asks `[y/N]` on your terminal; only a yes records the act. It refuses with no terminal (an agent's shell has none) and inside the agent's sandbox, before it asks anything. The sign-off's log fingerprints are found by the tool. The long forms (`sf.py record-registration --study ... --by human:<id> --local` and the like) still work, for scripts. Each prints the act's checksum. Then commit the study and `acts/` (the agent may): the unblinding refuses a registration that is not in a commit. The standing is `approved on this machine`: it unblinds held-out data and signs a local finding, labelled local everywhere, and claims nothing about anyone else having verified it.

**Anchoring, if you want it.** A local history can be rewritten. Push the repository to any remote, or post the printed checksum somewhere that keeps dates, and the time of the registration is shown by something you do not control.

**Moving to GitHub later.** Push the repository to a host and switch the factory's platform to `github`: local acts keep their standing, and new acts follow the host's route.

**Where the agents write.** Inside the session nothing new can be made at the repository's top: the kernel's guard grants writing below the top, never the top itself, which holds `acts/`. The launcher therefore makes `intake/`, `explorations/`, `studies/`, `record/` and `knowledge-queue/` before it starts the session (`folders_made_at_start` in harness.yaml), and the intake files, the request in the scientist's words and the fit note, go in `intake/`. Working data stays outside the repository; `explore.py start` and `sf.py start` refuse a data file inside it.

## Backends

The ledger's guard is one small interface in `tools/sandbox.py` (`ledger_guard`, `ledger_command`), and the kernel enforces it. On Linux it is Landlock. On a Mac it is Seatbelt, macOS's own sandbox: the launcher starts the session with `/usr/bin/sandbox-exec` and a profile that allows everything but writing the ledger's folder (and Apple events and `open`, by which a program outside the sandbox could be made to act); every process the session starts inherits it. The same backend sandboxes each analysis and each command of a plan, and on a Mac also keeps them off the network, but for the unblinding's fetch. Apple calls `sandbox-exec` deprecated and still ships it. On Windows or an older Linux there is none: local acts still work, and the standing and the settings check say "the agent's sandbox is not enforced by the kernel here".
