---
description: "An agent the log names as having done none of the study left a verdict after the finding was attached; a fresh context is declared, not verified."
type: deterministic
check: review-recorded
---

An agent the log names as having done none of the study left a verdict after the finding was attached.

The study tool works this out from the study's log (`sf.py scorecard`); no model is asked. What it checks is names: the reviewer's name is none of those that started the study, ran a test, a dry run or the unblinding, attached the finding, registered or signed. Nothing in the log can show that the review ran in a fresh context, so where a verdict stands the scorecard says `declared in a fresh context, not verified` (factory version 0.49.1), never `pass`. With no verdict it says `fail`; before the unblinding, `pending`.
