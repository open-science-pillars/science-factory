---
name: write-the-result-page
description: "Write the plain words of a study's result page (RESULT.md), one phone screen, at the finding step: what the result means and the caveats that would change the conclusion; the tool fills every number, figure and the standing from the output record. Use right after the finding is attached."
---

# Write the result page

The result page is what the scientist reads first: one phone screen, at the top of the study folder, and first in the request to sign off. The tool writes its lines from the record (what the estimate is of, from the plan's `headline.of` or the primary estimate's statement; the estimate with its interval at the digits the interval supports; the verdict or "an estimate registered in advance, with no verdict"; how the study stands; the unblinding's figure, else the finding's, else a line saying there is none; a line for each rival the plan names, ruled out by this record at the interval's level or still standing) and you write only the plain-words slots. Your words say no more of a rival than its line: it is not a verdict of the plan's rule, ruled out keeps "by this record at" its level, and still standing is not supported. Where the plan names a design whose words give the verdict (a validation: meets the requirement, does not meet it, cannot tell), the tool's line uses them and a validation that decides carries the tool's line on its requirement; for an estimate your words give no verdict in the design's words either, and the tool refuses a page that does. A forecast (`design: forecast`) has the tool's line on the day it was issued and the day it was scored and how the observation fell; for one prediction it says one forecast cannot show skill, and your words claim none. The scientist's settings (`outputs.result_page` in `factory/factory.yaml`: about 250 words, one figure, at most three caveats, and any sections they add) set its size, and the tool refuses a page over them.

## Steps

1. **After `sf.py attach`**, write the words file, `studies/<STUDY>/finding-draft/result-words.yaml`:
   - `means`: one or two sentences, in the scientist's words, on what the number means for their question. No result the output record does not hold: quote a number as an output record gives it, or say it in words. Years and version numbers are words (1970 to 2009, version 3 and 4), and a decimal, a negative number or a count is a result.
   - `caveats`: a list, at most as many as the settings allow, each a sentence on something that would change the conclusion (a review point marked major, what the held-out data cannot cover, a choice the plan fixed that would move the number). At least one: the caveat that changes the conclusion is never left off. Minor points do not go here.
   - `sections`: only when the settings add sections; one entry for each heading, in plain words.
2. **Write the page.** `uv run tools/sf.py result --study studies/<STUDY> --by agent:analyst --model <your model> --file studies/<STUDY>/finding-draft/result-words.yaml`. A refusal says what to change: too many words, a missing caveat, a number no output record holds. Fix your words, never the page by hand: a page edited after it was written is refused at the review.
3. **Hand back** to the coordinating agent: the review agent reads the page with the finding, and the request to sign off shows it first. At the sign-off the tool refreshes the page's standing line itself.

A preliminary result needs no separate step: `explore.py preliminary-result` puts the same one screen at the top of `preliminary-result.md` from the preliminary result's `estimate`, `summary` and choices (and its `sections`, when the settings add any).
