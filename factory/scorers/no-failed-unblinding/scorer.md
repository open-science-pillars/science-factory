---
description: "No unblinding was used up on a run that crashed."
type: deterministic
check: no-failed-unblinding
---

No unblinding was used up on a run that crashed: the tests and dry runs should have caught it. This check reads how an unblinding ended (finished or failed), never which way its result fell.

The study tool works this out from the study's log (`sf.py scorecard`); no model is asked. A check that cannot be judged yet says `pending`, never `pass`.
