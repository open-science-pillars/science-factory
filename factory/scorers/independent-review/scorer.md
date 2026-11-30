---
description: "An agent that did none of the study left a verdict after the finding was attached."
type: deterministic
check: review-recorded
---

An agent that did none of the study left a verdict after the finding was attached.

The study tool works this out from the study's log (`sf.py scorecard`); no model is asked. A check that cannot be judged yet says `pending`, never `pass`.
