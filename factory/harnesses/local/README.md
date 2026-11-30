# The local harness: a science factory on one machine

For a scientist who works alone, on one machine (Linux or a Mac), with no platform. The steers (the so what, the acceptance of drafts) are told to the agent, as everywhere. The acts that open or spend fresh data or sign a finding (the lock, the void, the signature) are made by you, in a terminal of your own, and kept in a ledger the agent's sandbox can read and never write. The guarantee is the sandbox, not a ceremony: the act command refuses unless it can write the ledger, so an act that is there was made outside the agent's sandbox.

## Set up once

1. In `factory/factory.yaml`, the `procedure.platform` block says `harness: local` and nothing else, and each act in `acts_by_people` says `route: local` (the lock with `opening_needs: confirmed-on-this-machine`). Record the change (`sf.py log-change`).
2. Render the Claude Code files: `uv run factory/harnesses/claude-code/render.py`. In local mode it also writes `.claude/settings.json`, which denies the agent writes to `acts/` (its file tools, and its shell through Claude Code's own sandbox).
3. Start every agent session through the launcher, which denies the ledger's folder to the session and all it starts, by the kernel where this machine has a backend: `uv run factory/harnesses/local/sandboxed.py -- claude`.
4. Run the settings check: `uv run tools/doctor.py --repo .`. It says whether the kernel backend is here, whether the ledger's folder is yours and not writable by others, and whether the settings are rendered (at 0.43.0 it reports them missing even when rendered: it compares them with `harness.yaml`'s list alone, while `render.py` also denies the acts' commands).

## An act

The agent writes the request (`sf.py request-lock`, `request-signature`, `request-void`) and tells you. You read it (the thirty seconds first) and, if it is yours, run one command in your own terminal, not in the agent's session:

```
uv run tools/sf.py lock --study studies/<study> --by human:<you> --local
uv run tools/sf.py signature --study studies/<study> --by human:<you> --decision signed --local
uv run tools/sf.py void-unread --study studies/<study> --test held-out --by human:<you> --reason "..." --local
```

Each prints the act's checksum. Then commit the study and `acts/` (the agent may): the opening refuses a lock that is not in a commit. The standing is `confirmed on this machine`: it opens fresh data and signs a local finding, labelled local everywhere, and claims nothing about anyone else having verified it.

**Anchoring, if you want it.** A local history can be rewritten. Push the repository to any remote, or post the printed checksum somewhere that keeps dates, and the time of the lock is shown by something you do not control.

**Moving to GitHub later.** Push the repository to a host and switch the definition's platform to `github`: local acts keep their standing, and new acts follow the host's route.

## Backends

The ledger's guard is one small interface in `tools/fence.py` (`ledger_guard`, `ledger_command`), and the kernel enforces it. On Linux it is Landlock. On a Mac it is Seatbelt, macOS's own sandbox: the launcher starts the session with `/usr/bin/sandbox-exec` and a profile that allows everything but writing the ledger's folder (and Apple events and `open`, by which a program outside the sandbox could be made to act); every process the session starts inherits it. The same backend fences each look and each command of a plan, and on a Mac also keeps them off the network, but for the opening's fetch. Apple calls `sandbox-exec` deprecated and still ships it. On Windows or an older Linux there is none: local acts still work, and the standing and the settings check say "the agent's sandbox is not enforced by the kernel here".
