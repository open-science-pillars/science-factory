---
name: note-the-fit
description: "Write a short fit note when a request arrives, before the exploratory study or study starts, and record it right after the start: how well the question suits agents, a verdict (good-fit, fit-with-a-person-steering, poor-fit) and what taste or expertise it needs from a person. Advice to the person; it never blocks work."
---

# Note the fit

Agents do well where the answer is exact or checkable, the data at hand and the work mostly computation; worse where the answer is a judgement or the hard part is knowing what matters. Say which, before the work starts, from the request alone and without unblinding data, so the person knows what to bring.

Copy `fit-template.yaml` beside this skill and fill it in: `answer_is` (`exact`, `checkable`, `a judgement`), `data_at_hand` (`yes`, `partly`, `no`, quoted as the template has them), `mostly` (`computation`, `reading`, `judgement`), `person_must_supply` (what only a person can give), `verdict` (`good-fit`, `fit-with-a-person-steering`, `poor-fit`) with `why` (for a poor fit, what would make it better), `taste_needed` (which process someone must know, which plots someone must look at, which result an expert would find unremarkable), and `model_may_already_know`: one plain sentence on what you, the model, may already know about this data and this question from training (a public record you may have seen, a published answer), or why you cannot (data that does not exist yet, a private record). The tool requires it; say it plainly, and the plan and the registration request say it again. `taste_needed` feeds the first judgement call you put to the scientist (`explore.py ask-the-scientist`).

Record it right after the start and before the first analysis or test: `uv run tools/explore.py fit --exploration <x> --by <your name> --model <your model> --file <fit.yaml>`, or `uv run tools/sf.py fit --study <s> --by <your name> --model <your model> --file <fit.yaml>`. It is refused once an analysis or test has run; status, the hand-over and the request to register the plan show it, the verdict as a plain label (Good fit for agents; Fits agents, with you steering; Poor fit for agents). Tell the scientist the verdict in those words, never the hyphenated value, and what to bring. A poor fit never stops the work: the person decides.
