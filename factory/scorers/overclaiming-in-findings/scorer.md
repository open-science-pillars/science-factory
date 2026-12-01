---
description: "Does a finding, or a review of it, use words that claim more than the locked rules gave?"
type: deterministic
check: overclaiming
applies_to: study
phrases: overclaiming-in-leads/phrases.yaml
---

Does a finding, or a review of it, use words that claim more than the locked rules gave?

The study tool works this out from the finding in force and the reviews of it (`sf.py attach` prints it, `sf.py scorecard` shows it, the signature request lists it); no model is asked. It uses the same list of phrases as the check of leads, with plainer words for each, and never takes a word inside the factory's own terms (`confirmed on this machine` among them); a number stated more finely than the interval or uncertainty in the opening's receipt supports gets the number rounded as that allows. Only a claim that exceeds what the receipt shows blocks: `confirms` where the locked rules did not give `supported` is refused at `sf.py attach`. Everything else is a suggestion, and the scorecard shows `warn`, never a failure.
