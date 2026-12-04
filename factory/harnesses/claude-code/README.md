# The harness for Claude Code

This harness starts each agent as a Claude Code subagent with its skills, and with what Claude Code denies it, rendered from its file. The agents and skills themselves are the files in `factory/agents/` and `factory/skills/`; nothing an agent needs is defined here. **Claude Code has never run it**: the scripts test themselves, and nothing more has been shown.

| File | What it does |
|---|---|
| `render.py` | writes `.claude/agents/<name>.md` (each with its `disallowedTools`), `.claude/skills/<name>/`, `.claude/settings.json` and `.mcp.json` from the agent and skill files; `--check` fails when what is on disk is missing, stale, edited by hand, or has no source |
| `run_role.py` | starts one agent in a fresh context (`claude -p --agent <name>`) and keeps its task, its answer and the model that ran it in its own place, `record/<name>/` |
| `harness.yaml` | the models an agent may declare under this harness, and what it holds |

The rendered files are committed, so the repository works when opened in Claude Code: start the coordinating agent with `claude --agent coordinating`, or one agent at a time with `run_role.py`. After changing an agent or a skill, run `uv run factory/harnesses/claude-code/render.py` and commit both. Each rendered agent is given the two read-only wiki tools, `openwiki_search` and `openwiki_read`, from the server `.mcp.json` names `openwiki` (by default `tools/wiki_server.py`). `.mcp.json` also names `factory` (`tools/factory_server.py`), for a scientist's own session ([docs/USING-IT-FROM-CLAUDE.md](../../../docs/USING-IT-FROM-CLAUDE.md)); no rendered agent is given its tools, and each is denied them. Every server comes from `mcp_servers` in `factory.yaml`; each rendered agent carries only the servers its own file names (`mcp_servers`) and is given no tool of any other. A credential is named in `.mcp.json` as `${NAME}`, filled in from the environment by Claude Code, never written. A role whose file declares `web: true` (the writer and the review roles, which read published work after the finding) is also given WebSearch and WebFetch; the analyst, coordinating and curating roles are not. That those two fetch no page showing values of held-out data before its unblinding rests on their files' instructions.

**What the deny rules hold**, if Claude Code honours `disallowedTools` in a subagent's file (it has never been run): an agent cannot Read or Edit a place its file says by `path:` it must never see, so the review agent is kept out of the analyst's account (`record/analyst/`) and every other agent's place in `record/`; no agent edits the factory, the tools, the wiki, the workflows, the rendered files, the acts ledger, a log, an output record, a verdict, a request or a hand-over by hand; no agent, and no session in the repository (`.claude/settings.json`), runs the person's acts or their practice forms; no agent is given the factory server's tools. The guarantee that an agent cannot make a person's act is not these rules but GitHub's approval, or in local mode the kernel sandbox (`factory/harnesses/local/`).

**What stays instruction**: that an agent runs only the commands its file lists, writes only where its file says and types no person's name; a read of a denied place through the shell; a script run through an analysis or a plan's step can use the network and, without the kernel sandbox, open a path it builds; a conversation started without the rendered agent (plain `claude`) is held only by `.claude/settings.json`, which denies it the person's acts; and whether the coordinating agent passed the reviewer anything the author said is not checked.

```
uv run factory/harnesses/claude-code/render.py --check
uv run factory/harnesses/claude-code/render.py --selftest
uv run factory/harnesses/claude-code/run_role.py --selftest
```
