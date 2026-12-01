---
description: "Does a lead, or a review of it, use words that claim more than an exploration can show?"
type: deterministic
check: overclaiming
applies_to: exploration
phrases: overclaiming-in-leads/phrases.yaml
---

Does a lead, or a review of it, use words that claim more than an exploration can show?

The exploring tool works this out from the lead as it stands and the reviews of it (`explore.py lead` prints it, `explore.py status` shows it); no model is asked. For each phrase of `phrases.yaml` beside this file, and each number stated more finely than the uncertainty beside it supports, it names the phrase and the line and suggests plainer words (the number rounded as its uncertainty allows). It never takes a word inside the factory's own terms (the standings, a confirming study, the verdict words as a plan defines them). In a lead it suggests and never blocks.
