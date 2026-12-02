# Harnesses

A harness starts an agent from its file (`factory/agents/<name>/agent.md`) and holds it to that file while it works, or carries the acts by people that unblind or sign. The agent files depend on no harness. Each harness has a `harness.yaml` that says what it starts, which models an agent's file may declare under it, and what it holds as against what stays instruction; `tools/check_factory.py` checks each agent's harness and model against it. What each one enforces is in list 2 and list 3 of `docs/WHAT-IS-ENFORCED.md`.

- `claude-code/`: Claude Code subagents and skills, rendered from the agent files, with the deny rules each file implies and a fresh context for each agent. Claude Code has never run it.
- `github/`: starts no agent. It carries the registration, the sign-off and the retry as pull requests on GitHub, with auto-merge on, and asks GitHub who approved.
- `local/`: starts no agent. For local mode: it keeps the registration, the sign-off and the retry in a ledger the agent's sandbox cannot write, and its launcher (`sandboxed.py`) starts the agent's session with that ledger denied by the kernel (Landlock on Linux, Seatbelt on macOS). It has not run on a study.
