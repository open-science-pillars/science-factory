---
description: "The registration was in a commit before the held-out data was unblinded."
type: deterministic
check: registration-committed-before-unblinding
---

The registration was in a commit before the held-out data was unblinded (the blind test harness, in its throwaway directories, is the one named exception).

The study tool works this out from the study's log (`sf.py scorecard`); no model is asked. A check that cannot be judged yet says `pending`, never `pass`.
