# Using it from Claude

*A reference for agents and maintainers; a scientist just asks Claude ([FOR-SCIENTISTS.md](FOR-SCIENTISTS.md)). It uses the factory's names, as the commands and the record do (the lock, fresh data, the opening, a lead, the so what, a receipt, the steward); what a scientist reads says register the plan, hold-out data, unblinding, preliminary result, is it worth testing?, output record and the scientist who signs off, and [the words](WORDS.md) set the two side by side. The briefing tells Claude to speak the scientist's words.*

`tools/factory_server.py` lets you ask the factory in plain words from your own Claude session. It is a Model Context Protocol server whose tools each wrap a command of `tools/`, so it gives the command line's answer and names that command. Ten tools read: what waits on you (here or across a group's hub), a briefing, where work stands, a lead and its reviews, a figure, the report, the fit note, who did what, the wiki, and the definition's version and validity. Three take in work: your request, the fresh data proposed from metadata, the start of an exploration. What it refuses is row 1.33 of [WHAT-IS-ENFORCED.md](WHAT-IS-ENFORCED.md). Claude has not called it yet; it has run by hand over standard input.

## In Claude Code

The repository's `.mcp.json` names the server `factory`, with the repository as its one workspace, beside the wiki server. The harness writes that file (`uv run factory/harnesses/claude-code/render.py`; `--check` fails when it drifts), so a study repository's copy gets it too. Open the repository in Claude Code and approve the project's servers. Rendered agents are not given these tools. In local mode, start Claude Code through the launcher (`uv run factory/harnesses/local/sandboxed.py -- claude`): the servers then run inside the agent's sandbox with it, and can read the acts ledger but not write it.

## In Claude Desktop

Add the server to Claude Desktop's configuration file (Settings, Developer, Edit Config) with absolute paths, one `--workspace` for each repository where your science lives, and restart it:

```json
{
  "mcpServers": {
    "science-factory": {
      "command": "uv",
      "args": ["run", "--script", "/home/you/my-science/tools/factory_server.py",
               "--workspace", "/home/you/my-science",
               "--workspace", "/home/you/other-science",
               "--wiki", "/home/you/my-science/openwiki"]
    }
  }
}
```

If `uv` is not found, give its full path as `command`. A workspace is named by its folder. One with its own `factory/` is served with it only when every file there a tool could run is the server's own; otherwise the server does not start, and you start one from that workspace's own tools.

## What Claude does first, and six things you might type

**At the start of a conversation**, before you type anything specific, Claude calls `briefing` (the server's instructions ask it to): what waits on you, each request with its thirty-second part (what you are deciding, the agent's recommendation as its view, what each answer leads to, what being wrong would cost) and where you act: the pull request to open, or in local mode the command to run in your own terminal.

**"What is waiting on me?"** The agent calls `waiting`: each item, since when, and the exact step, the command or the GitHub page.

**"Where does EXPLORATION-1 stand, and what did the reviewer find?"** It calls `lead`: the summary block, each review's verdict and whether it read the lead as it stands, and, when the lead waits for your so what, that you tell the agent your answer.

**"Show me the figures behind that lead."** It calls `figure` for the list, then each by look and checksum, with its caption, and asks you to look yourself.

**"Does the second gauge drift in summer? We have only looked at 2023 and 2024."** It writes your request in your words (`submit_request`), describes the data from its date column and proposes a later period as the fresh data (`propose_fresh_data`), and shows you what would make it unfair. When you agree, it starts the exploration with that set aside (`start_exploration`).

**"Is our definition valid, and what has the factory done?"** It calls `factory_summary` and `report`.

**"What is waiting on me across the group?"** Started with `--hub` (a clone of the group's hub, [A-GROUP.md](A-GROUP.md)), it calls `waiting` with your GitHub login as `person`, which reads the hub's combined list as `tools/hub.py gather` last wrote it and keeps what waits on you; the knowledge tool then searches the hub's knowledge base unless `--wiki` says otherwise.

Standings come in the tools' words: on GitHub, with a read token in the server's environment, an act is asked of GitHub now, and without one the answer says what git shows; in local mode, what this machine's ledger holds.

## Why your acts are not tools

The lock, the signature and a void each say that a person decided, and they are worth something because the agent cannot make them: GitHub, not a typed name, says who approved, or in local mode the command runs outside the agent's sandbox. A tool the agent could call would let a conversation make them, with the agent typing your name. So no tool of the server records, prepares or verifies one (the agent writes a request with the tools directly), opens fresh data, promotes a method or changes the definition; where you must act, the answer says where: the pull request, or the command for your own terminal. The so what and an acceptance into the wiki are your word to the agent, which records it with the tools.
