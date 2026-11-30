---
description: "No opening was used up on a run that crashed."
type: deterministic
check: no-failed-opening
---

No opening was used up on a run that crashed: the tests and rehearsals should have caught it. This check reads how an opening ended (finished or failed), never which way its result fell.

The study tool works this out from the study's log (`sf.py scorecard`); no model is asked. A check that cannot be judged yet says `pending`, never `pass`.
