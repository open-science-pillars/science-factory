# Runners that were written down and never built

*A proposal, not part of the definition. Taken out of `factory/runners/` at definition 0.31.0 (owner decision 19 of 26 November 2026): the definition declares only what is built, so these three are kept here as ideas. Their full files, with every open question, are in the git history at commit `e473c4a`, under `factory/runners/`.*

A runner is where a job computes. The concept stays in the definition, with the contract every runner keeps (`compute/adapter.py`: a job spec, four verbs, markers and a run log) and the one runner built, `local`, which `compute/adapter.py conformance` passes against. Nothing in the study tool sends a job to any runner yet.

| Runner | Meant for | What was done |
|---|---|---|
| `batch-scheduler` | tests that cost a model run, and data that lives on a cluster; a cluster with a batch scheduler, Slurm and PBS as the models | the contract's twelve keys written down for it; no adapter |
| `cloud-batch` | openings, repeats across sites and scheduled re-tests, with a container pinned by digest, on a managed batch service or a CI job | the contract written down; no adapter |
| `maap` | methods that run beside mission data on NASA's Multi-Mission Algorithm and Analysis Platform | read in the platform's documentation (2026-11-25), never exercised: no algorithm registered, no job submitted, sixteen open questions |

To build one: put its file back in `factory/runners/` with `status: specified`, write its adapter, and set `status: built` only when `uv run compute/adapter.py conformance --runner <its file>` passes. The validator then checks its contract's keys as it checks `local.yaml`'s.
