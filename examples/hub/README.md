# A hub, built in a scratch folder

`uv run examples/hub/run.py` makes a hub for a made-up group and two member study repositories, one public and one private, each a local git repository pushed to a bare one that stands in for its repository on GitHub, and checks every step. It takes about forty seconds and ends with `hub example: PASS`; the scratch folder is printed (`--remove` removes it).

It runs the members' own workflow steps as the templates in `factory/harnesses/github/` say them, with bash and with a shell function where `gh` would answer, so each member puts `report.json` and `waiting.json` on its branch `factory-status`. Then `tools/hub.py check` reads both pins and names the private member as behind the shared version and as naming only one person; `gather` reads the public member from a stand-in for GitHub's raw files on the loopback address with no token, and the private member from a clone, and lists the private member as not read, with why, when it has neither; `waiting --person` gives each person what waits on them.

Nothing in the example asks GitHub anything or reaches the network; no agent and no language model runs in it.

It is separate from the stand-alone example, which takes about five minutes on its own; this one needs nothing from it.
