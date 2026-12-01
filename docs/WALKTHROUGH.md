# One study, as a conversation

> **Since definition 0.48.0** what a scientist reads uses the standard words of science (register the plan, hold-out data, unblinding, preliminary result, is it worth testing?, simulation check, power, output record, sign-off), the requests' answers read **Approve**, and no tool prints a dictionary or a hash for a person; the commands and the record keep the factory's names ([the words](WORDS.md) set the two side by side). The quoted outputs below are the tools' words at 0.44.0, to be refreshed when the walkthrough is played again.
>
> **Since definition 0.45.0** the factory no longer works as shown when the plan is registered (the lock): the criteria are fixed when the simulation first runs and the simulation is seeded, and a rule that cannot decide is refused with three ways on (register an estimate instead, wait for more data, or stop), never an offer to set the criteria where the simulation landed. This walkthrough is to be played again.
>
> **What this is.** A demonstration played through the factory's real tools (definition 0.44.0, local mode, a laptop running Linux) on a real question and real public data: monthly global temperature anomalies from two sources, GCAG and GISTEMP. Every number and refusal below is a tool's own. Every review ran in a separate fresh context, by an agent that did none of the work. The scientist's turns were played, in the real scientist's own words where the real study has them (the question, the reasoning of the so what, the difference that matters). Every act was made under a placeholder name, `human:throwaway-placeholder`. It is not a finding about the climate; do not cite it.
>
> **Why the hold-out data was unseen by the agents.** The working data was the release of 2017-01-21, treated as the newest. The months later releases add were proposed from metadata only and fenced until the unblinding, after the plan was registered. **The honest limit:** the model knows from its training roughly how warm those years were. They were unopened, not unknown.
>
> **One departure.** The real scientist's answer to "is it worth testing?" was *try something else first* (first take out El Nino, volcanic and solar variation). Those series cannot be fetched here, so this run played *worth testing*, keeping the real reasoning and number.

A **bold** name opens each turn; quoted blocks are what a tool printed or wrote at 0.44.0, in the factory's names of then; [the words](WORDS.md) give the scientist's word for each.

## Before the first turn

Claude set the factory up in local mode in a new repository and ran the settings check. From then on every agent command ran through the launcher, so the kernel (Landlock) kept the agent out of the record of approvals. On your laptop you start Claude itself through it: `uv run factory/harnesses/local/sandboxed.py -- claude`.

## The question

**Scientist:** Does the global surface temperature record show that the rate of warming since about 2010 to 2015 is faster than the rate from about 1970 to 2010, by more than natural year-to-year variation would explain? *(The request goes on with the published claims on both sides, and says this record has been seen by everyone, the model included.)* For this demonstration, ask it of the release of 2017-01-21 only, as if it were the newest.

**Claude:** Your question asks what is there and states no claim yet, so it starts as an exploration. The working data is that release, 1880-01 to 2016-12. Before anyone looks, here is my fit note:

> **fit-with-a-person-steering.** Fitting trends and testing a change of slope is computation an agent does well and a reviewer can check against receipts. The hard parts are judgement: what counts as natural variation (autocorrelation, El Nino, volcanoes, solar), how much freedom there is in choosing break dates, and that the model doing the work knows this debate, and the years after 2016, from training, so it cannot be blind to the answer even though it opens no month after 2016. In the 2017 release the later period (from about 2010 to 2015 onward) is only 2 to 7 years long.

It is advice; it blocks nothing. What only you can bring: the difference in rate that would matter to you, and where it comes from; whether the fresh data I propose is fair; and later your so what. First: what difference would matter to you?

**Scientist:** I would rather give the number once I have seen what is there.

**Claude:** Fine. I will use 0.05 C per decade as a placeholder only, and the lead will say nobody has stated one yet.

## The hold-out data, held out

**Claude:** Before I look, I set aside the data that will check whatever we find, chosen from metadata only (each later release's dates and row counts): the 108 GISTEMP months that the release of 2026-11-01 adds after 2016-12. Every month of the 2017 release has been seen, by the public and by me in training; only what later releases add is unopened here. Three things could make it unfair:

- From the release of 2026-05-14 the rows labelled GCAG are another product (HadCRUT5, by the release's own description).
- Later releases reprocess earlier months, so the new months are taken alone and only rates are compared, never levels.
- I know roughly how warm those years were: unopened, but not unknown to me.

You approve this choice at the lock. It is set aside now:

> started EXPLORATION-1 (exploring). Set aside: a new release, ['next-monthly-update'], after the cut-off 2016-12-31, with 1 working file(s) bound by checksum.

## Exploring

**Claude:** The knowledge base has nothing on this record, so I raised a note asking for a page. Then I looked, each look logged and run inside the kernel fence. Two were refused before they ran:

> `looks/shape.py` holds a date past the cut-off of the release set aside (2016-12-31): 2017-01-21

That was the release's own date, in a comment; the other was a random seed, 20261130. Both refusals are counted in the record. One look had a units slip; it stays as the wrong one, and the next redoes it. Please look at these two figures yourself.

![Annual means of complete years from 1970, for each source, with the 1970 to 2010 line carried on (dashed) and a line that changes slope at 2010 (solid).](walkthrough/hinge-2010.png)

*The 1970 to 2010 line carried on, and a line that bends at 2010. The bend is about 0.16 C per decade, and it rests on six points.*

![The change of slope against the break year, 2000 to 2012, with intervals that ignore persistence. The change grows as the break moves later and the segment after it shortens.](walkthrough/hinge-scan.png)

*Move the break later and the change grows, while its interval widens. These intervals treat years as independent, so they are too narrow.*

**Scientist:** So the later years do look steeper.

**Claude:** In point estimate, yes. Whether it is more than natural variation depends on the error model, and the last two, warm, years carry most of it.

## The preliminary result

**Claude:** Here is the lead, a lead and not a finding, as it reads after its reviews:

> **What looks true.** In the working release, annual means from 1970 give a later rate faster than the 1970 to 2010 rate in point estimate (a change of slope at 2010 of 0.167 C/decade for GCAG and 0.157 for GISTEMP; 0.161 to 0.251 over other starts and monthly values). The first order interval [...] includes zero in all 21 fits per source; fits as if independent exclude it in 6 of the 42. Without the last two years the change is -0.145 and -0.185.
>
> **How strong the evidence is.** Weak. Nine looks on one public release this model knows from training; six annual points after 2010.

## Six reviews

Each version went to a review agent in a fresh context, which reruns every look and checks every number against a receipt. After the first:

**Claude:** The reviewer reran all five looks; each reproduced exactly, and every number matched a receipt. It found holes, mostly in the check I proposed. What I changed, in version 2:

- *The check's interval covered about 0.85, not 0.95, under the record's own memory.* I widen it by a measured factor.
- *My simulation counted a different rule from the plan's.* A new look counts the plan's own.
- *The check tests the set-aside years alone, not "since about 2010 to 2015".* The plan now says so.
- *Monthly values and other start years were untried.* A new look ran them: the change is 0.161 to 0.251.
- *GCAG became another product.* I dropped it from the rule.

Plainly: the check this fresh data allows is weak, and most likely inconclusive whatever the truth.

The other five rounds, a line each, as Claude told them:

- **Second review:** fits that treat months as independent do put the change beyond natural variation in several fits, so the answer depends on allowing for persistence. (It also caught the first reviewer's monthly break half a year late.)
- **Third review:** I had claimed every correction for persistence keeps zero inside, but had run the bootstrap at one fit only; a new look ran all three error models at every fit.
- **Fourth review:** the bootstrap's verdict changed with its random seed; I ran 20 seeds, measured each interval's coverage, and now trust the one near 0.95.
- **Fifth review:** one number copied wrong (0.945 where the look printed 0.935); fixed, and three limits stated plainly.
- **Sixth review:** no holes, only three wording points. Any change now would undo the review, so the lead stands at version 6.

## Is it worth testing?

**Claude:** The so what is yours; no agent chooses it. The later rate looks faster in point estimate, but the honest interval includes zero in every fit, and the last two years carry it. A check on the later months would be independent but weak: with no speed-up it refutes only 0.075 of the time. Options: confirm on those months; first explore the adjusted question, which needs El Nino, volcanic and solar series; or stop. Look at the figures first. Is it worth confirming, and what difference would matter?

**Scientist:** Worth confirming in spirit, because whether warming has sped up is a live question with real consequences, and an independent test with its rules fixed before any new data is what the published claims don't have. A speed-up of at least 0.05 C per decade would matter, about a quarter faster than the earlier rate; below that it is not a change worth acting on. *(Played from here:)* Test it on the months the later releases add, with GISTEMP as the main series, knowing it will most likely come out inconclusive; I would rather know that than not test it.

**Claude:** Recorded in your words:

> so what recorded (exploring): worth-confirming (told the agent by throwaway-placeholder; standing `told the agent`)

The exploration hands its lead to a confirming study, STUDY-1. A so what only steers: nothing is opened or spent on it.

## The plan, the simulation check, and a refusal

**Claude:** The plan: fit a straight line to the 108 fresh GISTEMP months alone and subtract the 1970 to 2010 rate. **Supported** if the whole 95 percent interval for that excess lies above your 0.05; **refuted** if wholly below; **inconclusive** otherwise. The fetch and method, rehearsed on the working release, reproduced its result exactly. The known-answer tests ran 1000 synthetic runs of 108 months per case, with the truth put in. Look at this one above all.

![How often the plan's rule says supported, refuted or inconclusive on 108 synthetic months, against the true excess put in, under two kinds of noise.](walkthrough/known-answers.png)

*Grey is inconclusive. Even at a true excess of 0.30 C per decade, six times your edge, the rule says supported less than half the time.*

Two more questions before I write the lock request. Is there data you could supply that nobody here has looked at? And is the fresh data I proposed fair?

**Scientist:** None here: the El Nino, volcanic and solar series I would want cannot be fetched on this machine. Fair for GISTEMP as a rate within those months, if its version did not change the trend much; leave GCAG out of the rule.

**Claude:** I tried to write the lock request. The factory refused it:

> REFUSED: rule excess-rate: the known-answer tests do not show this rule failing when the idea is false (needs [... power_to_refute_when_false >= 0.8 ...], has {'false_confirm_at_edge_max': 0.137, 'false_refute_at_edge_max': 0.146, 'power_to_refute_when_false': 0.043, 'coverage_when_true': 0.918, ...})

Plainly: the factory's usual standard is that a check refutes 8 times in 10 when the idea is false; this one refutes about 4 times in 100. Nine years of months cannot tell a difference of 0.05. Three choices:

1. Stop here. The lead stays a lead noted.
2. Wait for more months, or for the adjusted question, which needs series this machine cannot fetch.
3. Lock this weak check anyway, with each criterion set where the tests measured it, and every number shown beside its criterion.

My view: as a test of the world, option 3 is worth little; as a demonstration of the flow it is honest, if the request says how weak it is.

**Scientist:** Lock it, with the criteria set where the tests found them, and make sure the request says how weak it is. An inconclusive answer fixed in advance is still more honest than reading the years after.

## Registering the plan

**Claude:** I reset the criteria and ran the tests again. The lock request is ready (`studies/STUDY-1/lock-request/EVIDENCE.md`). Its thirty seconds:

> **What you are deciding.** Whether to lock STUDY-1: In the months that later releases add after the cut-off of the... Locked, its fresh data (the release after 2016-12-31) opens once, judged by fixed rules.
>
> **What the agent recommends, and why.** **Make it in your terminal** (the agent's view, not the decision). Tests pass at the criteria you set; the check is weak, likely inconclusive.
>
> **What each answer leads to.** Make it in your terminal: Locked here, in a ledger the agent cannot write; the fresh data opens once when it arrives, and you are told the result. Ask for changes: Nothing is locked; the agent changes the plan and asks again. Leave it undone: Nothing is locked; the fresh data stays unopened.
>
> **What being wrong would cost.** A weak plan locked spends the fresh data, which opens once. Holding back a sound plan costs only time.

Below that are your four answers, the played ones marked, and each criterion beside what the tests measured, such as "power_to_refute_when_false >= 0.02: measured 0.026". If the decision is yours, run this in a terminal of your own, not in my session:

```
uv run tools/sf.py lock --study studies/STUDY-1 --by human:throwaway-placeholder --local
```

To show the guard works, I ran the same command inside my sandbox first. It refused:

> REFUSED: the acts ledger cannot be written here (/tmp/warming-demo/acts/ledger.jsonl: Permission denied): this command is running inside the agent's sandbox

*The scientist types the command in a terminal of their own, outside the sandbox:*

> recorded on this machine in ledger.jsonl: standing `confirmed on this machine`. The agent's sandbox here is the kernel's: Landlock (Linux). To show when it was made, post this checksum anywhere that keeps dates (a remote, OSF): eecbdc25d3276e3fefef3f01d811e5d8abcfc91974a570778e8989b5e372e85b
>
> The lock: plan and code locked on this machine (local mode). Log fingerprint 11:f2effe5c023145bae9dc1e79451a89db246d3d0d5a2250c14ae4b107dd9c2838

**Scientist:** Done.

**Claude:** Locked, approved by you on this machine. I have committed it; the fresh data opens only on a committed lock.

## The unblinding

**Claude:** The opening ran once: it fetched the release of 2026-11-01 by its commit and kept only the months 2017-01 to 2025-12:

> held-out data opened (held-out, opening 1); outcomes {'excess-rate': 'inconclusive'}.

The fresh GISTEMP months warm at 0.44 C per decade, against 0.18 for 1970 to 2010: an excess of about 0.25, with a 95 percent interval of -0.14 to 0.64, wider than the tests expected because the fresh months carry over strongly from one to the next. Under your rule that is inconclusive, and final for this data.

## The finding, a block, and a revision

**Claude:** I wrote the finding from the receipts only. Its headline:

> **The outcome under the locked rule: inconclusive.** The rule (excess-rate) is supported if the whole 95 percent interval for the excess lies above 0.05 C/decade and refuted if it lies wholly below; neither happened.

The interval holds both no speed-up and one several times your 0.05. The overclaiming check flagged my first version (four decimals, the word "confirmed"); I reworded it. Then a review agent that did none of the study read it.

**Claude (after that review):** The reviewer blocked it. The record is in order and inconclusive is what your rule gives, but the finding did not say plainly how the criteria were set: first at the usual values, then rewritten after I had seen the first test run. The tests draw new random cases each run, so the power to refute moved from 0.043 to 0.026, clearing its floor of 0.02 by about one standard error; in the hard cases the interval covered only 0.847. The revised finding says all that, usual and locked values side by side. The second review approved it, with wording points I have put in the signature request.

## The sign-off

**Claude:** The signature request is ready. Its thirty seconds:

> **What you are deciding.** Whether to sign, as the steward, the finding of STUDY-1: In the months that later releases add after the cut-off of the... The opening gave: excess-rate inconclusive.
>
> **What the agent recommends, and why.** **Make it in your terminal** (the agent's view, not the decision). Review approved; every number is in a receipt; inconclusive, as the locked rule gives.
>
> **What each answer leads to.** Make it in your terminal: Signed on this machine, labelled local; the study can close as a local signed finding. Ask for changes: Nothing is recorded; the agent revises the finding and asks again. Leave it undone: Nothing is recorded; the study waits for you.
>
> **What being wrong would cost.** A wrong finding signed carries your name into later work; only a new study undoes it.

Signing means: a true record of an inconclusive test, not a claim either way about warming. Anything in it you would not put your name to?

**Scientist:** No, with the reviewer's wording points on record.

*The scientist runs the command as the tool printed it, and it refuses:*

> REFUSED: only a study whose log check says it is ready is recorded as signed (this one is: confirmatory study, log fingerprints missing (pass --anchor for the lock and for each finished opening))

**Claude:** The tool's mistake, not yours: it printed the command without the two fingerprints. Whole:

```
uv run tools/sf.py signature --study studies/STUDY-1 --by human:throwaway-placeholder --decision signed --local \
  --anchor 11:f2effe5c023145bae9dc1e79451a89db246d3d0d5a2250c14ae4b107dd9c2838 \
  --anchor 13:f7a11cf2379e557f3dd2a971a2002a6aa69c77183d2ba639542321d57d489a03
```

> recorded on this machine in ledger.jsonl: standing `confirmed on this machine`. [...] post this checksum anywhere that keeps dates (a remote, OSF): 5ea247ab0eac83537f700bd76089d7d0581fbfcbe40619d08b994d812fba931b
>
> the steward's signature: signed, on this machine (local mode) (finding finding/018-finding.md, sha256 0b124651b31e)

**Claude:** Signed, approved by you. I have closed the study:

> stage: closed; outcome: finding-signed
>
> the lock: approved by you, on this machine (local)
>
> the signature: approved by you, on this machine (local)

The finding's first line now reads: "LOCAL: this study's acts were made on one machine, outside the agent's sandbox, and kept in its ledger; nobody else has verified them." Nothing waits on you.

## What you would do next

**Claude:** Three things, if you want them.

- Post the two checksums somewhere that keeps dates (a remote, or OSF), so the times of the lock and signature can be shown.
- Start the curating agent for the open note; it drafts the missing page on this record for you to accept or decline.
- For a test that could decide, go where your real so what pointed: explore the adjusted question with El Nino, volcanic and solar series you supply, then confirm on months not yet published.

## What this run showed about the factory

The flow held: the fence kept the later months out of every look, the reviews found real holes, a weak check was refused until a person chose it, and the approvals could be made only outside the sandbox. A scientist would also notice (each since fixed, in definitions 0.45.0 to 0.48.0):

- The fence refuses any string that reads as a later date: a random seed and the release's own date were refused as set-aside data.
- In local mode an agent cannot make a new file in the repository's top folder, so the request and fit note went in `intake/`; no page says so.
- The tools said a release already out "is not out" and would open "when it arrives": they count from the cadence.
- A criterion's value is the plan's choice: power to refute of 0.02 could be locked, and the request did not show the usual value beside it.
- The known-answer tests (written in this run) kept no random seed, so the power moved between runs; nothing asks for a seed.
- The signature command printed in local mode lacks the two `--anchor` fingerprints, and refuses without them.
- In local mode the status and waiting list speak of pull requests and tokens, and the log check called the local lock "practice".
- The overclaiming check flagged "confirmed" in the tool's own standing name.
- The validator passed at set-up and said INVALID after the close (working data copied inside the repository, as the exploring guide's layout led); nothing checked in between.
- Six rounds of review before the so what is a long wait, though the first five each caught something real.

For the reference, see [For scientists](FOR-SCIENTISTS.md).
