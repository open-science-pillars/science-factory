---
description: "The study log, the output records, the record of what has been unblinded and the registered plan and code all check out."
type: deterministic
check: log-checks-out
---

The study log, the output records, the record of what has been unblinded and the registered plan and code all check out, as far as the files in the workspace can show (a rewritten log shows only against a commit or a posted fingerprint).

The study tool works this out from the study's log (`sf.py scorecard`); no model is asked. A check that cannot be judged yet says `pending`, never `pass`.
