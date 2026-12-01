# One study, as a conversation

> **What this is.** A demonstration played through the factory's real tools (definition 0.48.0, on your own machine, a laptop running Linux) on a real question and real public data: monthly global temperature anomalies from two sources, GCAG and GISTEMP. Every number, figure and refusal below is a tool's own; the published works came from a real web search. Every review ran in a separate fresh context, by an agent that did none of the work. The scientist's turns were played, in the real scientist's own words where the real study has them (the question, the difference that matters and its reason, the reasoning on "is it worth testing?"), and are marked. Every approval was made under a placeholder name, `human:throwaway-placeholder`. It is not a finding about the climate; do not cite it.
>
> **Why the hold-out data was unseen by the agents.** The working data was the release of 2017-01-21, treated as the newest. The months later releases add were chosen from metadata only, held out before the first look, and unblinded once, after the plan was registered. **The honest limit:** the model knows from its training roughly how warm those years were. They were unopened by this work, not unknown to the model.
>
> **One departure.** The real scientist's answer to "is it worth testing?" was *try something else first*: take out El Nino, volcanic and solar variation, then ask again. Those series cannot be fetched on this machine, so this run played *worth testing*, keeping the real reasoning and number.

A **bold** name opens each turn; quoted blocks are what a tool printed or wrote.

## Before the first turn

Claude set the factory up on this machine in a new repository and ran the settings check. Every agent command ran through the launcher, so the kernel (Landlock) kept the agents out of this machine's record of approvals. On your laptop you start Claude itself through it: `uv run factory/harnesses/local/sandboxed.py -- claude` (this session could not be, so Claude's own file writes ran outside the sandbox).

## The question

**Scientist (played; the real request):** Does the global surface temperature record show that the rate of warming since about 2010 to 2015 is faster than the rate from about 1970 to 2010, by more than natural year-to-year variation would explain? *(The request goes on with the published claims on both sides, and says everyone, the model included, has seen this record.)* For this demonstration, ask it of the release of 2017-01-21 only, as if it were the newest.

**Claude:** Your question asks what the record shows, with the periods only roughly set, so it starts as exploring: it can end in a preliminary result, never a finding. Before anything is looked at, my fit note:

> **Fits agents, with you steering.** Fitting trends and a change of slope is computation an agent does well and a reviewer can check against output records. The hard parts are judgement: what counts as natural variation (persistence of the noise, El Nino, volcanoes, the sun), how much freedom there is in choosing the break year, and that in the 2017 release the later period is only two to seven years long, so a small test can be fooled by a warm year or two at its end.
>
> **What the model may already know.** The model has seen this public record, the debate in the papers the request names and roughly how warm the years after 2016 were, so a test on months published after the 2017 release is unseen by this work but not by the model.

It is advice; it blocks nothing. You bring the difference that would matter, the periods, the noise model, whether the hold-out data is fair, and whether it is worth testing.

## What is published

**Claude:** Before looking, I read what is published:

- Foster and Rahmstorf (2026), [Global Warming Has Accelerated Significantly](https://publications.pik-potsdam.de/pubman/item/item_34119): with El Nino, volcanic and solar influences removed, acceleration at over 98 percent confidence.
- Hansen and others (2025), [Global Warming Has Accelerated: Are the United Nations and the Public Well-Informed?](https://ntrs.nasa.gov/citations/20250001491): a jump of more than 0.4 C over two years.
- Beaulieu and others (2024), [A recent surge in global warming is not detectable yet](https://eprints.lancs.ac.uk/id/eprint/224211): no change in rate beyond the 1970s in most records.
- Foster and Rahmstorf (2011), [Global temperature evolution 1979 to 2010](https://climate.fas.harvard.edu/sites/projects.iq.harvard.edu/files/climate/files/fosterrahmstorf_2011_globaltempevolution.pdf): the noise is not AR(1); trend errors widened with ARMA(1,1).
- Rahmstorf, Foster and Cahill (2017), [Global temperature evolution: recent trends and some pitfalls](https://doaj.org/article/b540e1f59ba04e6bb4b2636a157d8f4c): short-term changes of trend are within what is expected.
- Lenssen (2026), [How robust is our accelerometer?](https://www.realclimate.org/index.php/archives/2026/03/how-robust-is-our-accelerometer/): the raw series shows no detectable acceleration.

The knowledge base has no page on this record, so I raised a note that one should exist. One question first: is there data you could supply that nobody working on this has looked at?

**Scientist (played):** Nothing in this record; everyone has seen it to 2016. In a real study I would bring El Nino, volcanic and solar series, but not for this run.

## The hold-out data, held out

**Claude:** Then I propose, from metadata only (never a value), the months later releases add: 2017-01 to 2025-12, nine years, from the release of 2026-11-01.

> **Whether it exists yet.** It exists already. This work kept it unopened, but a model trained on public data may have seen it, so the test is out of sample for this work and not for what the model knows.

What would make it unfair: later releases reprocess earlier months, so compare rates, never levels; the 2026 release's GCAG is HadCRUT5, another product; GISTEMP may have changed version; nine years is short. You approve this when you register the plan. Held out now:

> started EXPLORATION-1 (exploring). Held out (the hold-out data, set aside): a new release, next-monthly-update, after the cut-off 2016-12-31, with 1 working file(s) bound by checksum.

## Exploring, and two judgement calls

**Claude:** Every look is logged and runs inside the fence; none was refused. I first wrote down the periods (from 1970, the bend at 2010), the line form and the noise models. Three looks in, the answer turned on a choice that is yours:

> **Which model of the year-to-year noise should the preliminary result, and the test after it, trust for the interval of the change in the warming rate?** The change of slope itself barely moves with the noise model, but whether its interval clears zero does. [...] With the break at 2012, 2013 or 2014, inside your "about 2010 to 2015", the interval allowing for autocorrelation (AR(1)) lies wholly above zero for both sources, and the ARMA(1,1) one never does.

The options: ARMA(1,1), as Foster and Rahmstorf (2011), widest, yet covering only 0.84 in synthetic runs against its 0.95; AR(1), covering only 0.69; or ordinary least squares on annual means. Look at the scan first.

![The change of slope against the break year, 2005 to 2014, with the AR(1) band (darker) and the ARMA(1,1) band (lighter), which holds zero at every break.](walkthrough/break-scan.png)

*Move the break later and the change grows while its band widens. The dashed 0.05 was drawn by the agent before you gave that number (see the first review).*

**Scientist (played):** Trust the ARMA(1,1) one. It is what Foster and Rahmstorf used, the monthly residuals plainly carry memory well past one month, and your runs show the AR(1) interval is too narrow. Keep the other two beside it so nobody thinks we hid them, and say that even ARMA(1,1) undercovers on nine years.

**Claude:** Recorded in your words. A second choice moves the answer. One continuous line bending at 2010 gives a change of 0.131 C per decade for GISTEMP, zero inside. Two separate lines, free to jump at 2010, give 0.336, zero just outside. Which should the preliminary result report?

**Scientist (played):** The continuous line at 2010. Nothing physical jumps in 2010, and two free lines let a seven-year segment tilt itself on the last warm years. Show the scan beside it, and say the two-line fit puts zero just outside.

![Monthly values and annual means from 1970 for GCAG and GISTEMP, with the continuous line that changes slope at 2010.](walkthrough/hinge-2010.png)

*The line that bends at 2010. The bend rests on seven years, the last two the warmest.*

## The preliminary result

**Claude:** As the tool wrote it, estimate first:

> **The estimate.** 0.131 C per decade (change of the GISTEMP warming rate at 2010, from 1970, ARMA(1,1) interval) (95 percent interval -0.167 to 0.428).
>
> **How strong the evidence is.** Weak. Nine looks on one public release the model knows from training; the later segment is seven years; with the last two years left out the change turns negative (-0.128 and -0.160).

## Two reviews

**Claude (after the first review):** It reran all nine looks; every number matched its output record. Two points change the conclusion. First, *the 0.05 C per decade was my number, not yours*: nothing on record has you giving it; I put it in and drew it before asking you. Second, *my two-line interval was too narrow*: I took its noise from the last 84 months alone; from the whole record, as everywhere else, zero is inside at 2010 (-0.126 to 0.799 for GISTEMP). I took the five tidies. So, two questions. Does your choice of line stand, now that two lines also leave zero inside?

**Scientist (played):** It stands, more easily than before.

**Claude:** And what difference in rate would matter to you, and where does it come from? A nine-year rate scatters by about 0.156 C per decade, so a test near 0.05 is likely unable to decide. You could keep 0.05, take 0.1, or register an estimate with no threshold.

**Scientist (played; the first sentence is the real scientist's):** A speed-up of at least 0.05 C per decade would matter, about a quarter faster than the earlier rate; below that it is not a change worth acting on. Keep 0.05, and say the agent put it in before I was asked.

**Claude (after the second review):** Nothing that changes the conclusion, five tidies; all eleven looks reran identically. I took three; the other two (under AR(1) the two-line fit lies above zero; one record names the wrong judgement call) the tool would take only with a new version, so I tell you them.

## Is it worth testing?

**Claude:** That answer is yours; no agent chooses it. The rate after 2010 looks faster in point estimate, but zero is inside under every noise model and both line forms, and a test on nine later years is likely unable to decide. Options: test it on the GISTEMP months later releases add; try the adjusted question first, which this machine cannot fetch; or stop. Please look at the figures first.

**Scientist (played; the first sentence is the real scientist's):** Worth confirming in spirit, because whether warming has sped up is a live question with real consequences, and an independent test with its rules fixed before any new data is what the published claims don't have. Test it on the GISTEMP months the later releases add, knowing it will most likely come out unable to decide; I would rather know that than not test it.

**Claude:** Recorded in your words; nothing is opened or used up on it. The exploration hands its preliminary result to a confirming study, STUDY-1.

## The plan, the simulation check, and a refusal

**Claude:** The plan: fit a straight line to the 108 new GISTEMP months alone and subtract the working release's 1970 to 2009 rate, both widened by your ARMA(1,1). A speed-up is claimed if the whole 95 percent interval lies above 0.05, ruled out if wholly below; otherwise the test cannot tell. A dry run of the fetch on the working release reproduced its file and estimate. The simulation check ran 1000 synthetic records per case, the truth put in, its seed drawn once by the tool and its criteria fixed at the usual values before it ran. Then I asked for the request to register the plan:

> REFUSED: rule excess-rate: the simulation check shows that this rule cannot decide on this data: false-positive rate 0.08 (needs at most 0.05); power 0.07 (needs 0.80). The criteria were fixed before the simulation ran, and they are not moved to what it measured. Three ways on: register an estimate instead [...]; wait for more data [...]; or stop [...]. Nothing was written

Plainly: with nine years, the rule rules out a speed-up 7 times in 100 when there is none; the factory asks for 80. Three ways on: register an estimate (fixed now, no verdict); wait for more data; or stop. Moving the bar is not one of them.

**Scientist (played):** Register an estimate. Waiting still leaves the spread well above 0.05, and the adjusted question needs series this machine cannot fetch. An estimate fixed in advance, read beside 0.05, is honest about how little nine years can say.

**Claude:** Done. Its one criterion is interval coverage at least 0.90, the usual value; the simulation measured 0.92, and 0.885 with a warm last 15 months.

![Left: how often the 95 percent interval covers the excess put in, against the criterion of 0.90. Right: the estimates when there is no speed-up, with 0.05 marked.](walkthrough/simulation-check.png)

*Right: with no speed-up at all, the estimate lands anywhere from about -0.4 to 0.5. Your 0.05 sits in the middle.*

Is the hold-out data I proposed fair to the question?

**Scientist (played):** Fair for GISTEMP, by rate and not level; GCAG is rightly left out now that it is HadCRUT5. I know roughly how warm those years were, and so does the model, so this tests the procedure more than the world.

## Registering the plan

**Claude:** The request to register the plan is ready (`studies/STUDY-1/lock-request/EVIDENCE.md`). Its top:

> **What you are deciding.** Estimate so far (data already seen): 0.3365 C per decade (95 percent interval -0.1922 to 0.8651). Whether to register the plan of STUDY-1 [...] Registered, its hold-out data is unblinded once: an estimate registered in advance, no verdict.
>
> **What the agent recommends, and why.** **Approve** (the agent's view, not the decision). An estimate fixed in advance; its checks passed.
>
> **What each answer leads to.** Approve: Registered here, in a record the agent cannot write [...] Not now: Nothing is registered; the hold-out data stays unopened.
>
> **What being wrong would cost.** A weak plan registered uses up the hold-out data; holding back a sound one costs only time.

(That "estimate so far" is the method on the release's own months 2010 to 2016, not the preliminary result's 0.131.) Below are your answers, played ones marked. If it is yours, run this in a terminal of your own, not in my session:

```
uv run tools/sf.py approve
```

Inside my sandbox it refuses: "this machine's record of approvals cannot be written here (Permission denied)".

*The scientist types it outside the sandbox:*

> You act as throwaway-placeholder (from git's user.email).
> Approve? [y/N] **y** *(played)*
> Recorded on this machine (standing: confirmed on this machine). The agent's sandbox here is the kernel's (Landlock (Linux)), so the agent could not have made it. [...]
> The plan is registered: the plan and its code are fixed on this machine, and the hold-out data can now be unblinded once.

## The unblinding

**Claude:** Registered, approved by you. The unblinding ran once: it fetched the release of 2026-11-01 by its commit and kept only the 108 GISTEMP months 2017-01 to 2025-12.

> Unblinded: the hold-out data (held-out) was opened once (unblinding 1). The estimate registered in advance: excess-rate 0.2552 (95 percent interval -0.1329 to 0.6433).

In plain numbers: the nine later years warm at about 0.44 C per decade against 0.18 for 1970 to 2009.

## The finding

**Claude:** I wrote the finding from the output records only. Its headline:

> The excess rate of the 108 GISTEMP months that later releases add after the release of 2017-01-21, over the 1970 to 2009 rate of that release, is 0.26 C per decade (95 percent interval -0.13 to 0.64).
>
> Set beside the 0.05 C per decade that would matter, the interval holds a slowdown of up to 0.13, no change at all, a speed-up of 0.05, and a speed-up several times larger. Nine years of months cannot tell these apart.

It says too that the warm 2023 and 2024 fall inside the window (in the simulation a warm end raised the estimate 0.07 to 0.09), and that the two rates come from two versions of GISTEMP: the releases' own processing scripts show version 3 in 2017 and version 4 in 2026, where the proposal had said only "may".

The first reviewer approved, with tidies (the version change among them); the factory cannot take a tidy into an attached finding, so I attached a revised one. The second reviewer approved that, with five tidies, which I put in the request to sign off for you to read. Anything you would not put your name to?

**Scientist (played):** No. It says what nine years can and cannot say, and that the warm years are inside the window. Sign it with those five beside it; the version change is what I would measure next.

## The sign-off

*This run predates definition 0.49.0. A request to sign off now begins with the result page, `RESULT.md`: one phone screen with the estimate and its interval first, how it stands and the caveats that would change the conclusion (here the warm end and the version change).*

**Claude:** The request to sign off is ready (`studies/STUDY-1/signature-request/EVIDENCE.md`). Its top:

> **What you are deciding.** The unblinding's estimate is 0.2552 C per decade (95 percent interval -0.1329 to 0.6433); an estimate registered in advance, with no verdict. Whether to sign off the finding of STUDY-1 [...]
>
> **What the agent recommends, and why.** **Sign off** (the agent's view, not the decision). Review approved. A warm end raised such estimates 0.07 to 0.09 in simulation; 2023 to 2024 lies inside.
>
> **What being wrong would cost.** A wrong finding signed carries your name into later work; only a new study undoes it.

Signing off means: a true record of an estimate fixed in advance and what it gave, not a claim either way about warming. If it is yours:

```
uv run tools/sf.py sign
```

*The scientist types it outside the sandbox:*

> Sign off? [y/N] **y** *(played)*
> Recorded on this machine (standing: confirmed on this machine). [...]
> Signed off on this machine: the finding finding/024-finding.md.

**Claude:** Signed off, approved by you; I have closed the study. `sf.py status`:

> STUDY-1: closed, as finding signed.
> The registration of the plan: approved by you, on this machine (local).
> The sign-off: approved by you, on this machine (local).
> Fit note: No fit note was written at intake [...]
> Open notes: NOTE-001.

The fit note line is the tool's mistake. The finding's first line reads: "LOCAL: this study's approvals were made on one machine, outside the agent's sandbox, and kept in its record of approvals; nobody else has verified them." Nothing waits on you.

## What you would do next

**Claude:** If you want them: a notebook that reruns the registered number before your own variations, or a draft of the methods and results for a paper; post the two checksums somewhere that keeps dates; start the curating agent for the two open notes; measure the version change (the 1970 to 2009 rate in the 2026 release beside the 2017 one) as a new study; and for a test that could decide, go where the real scientist pointed: the adjusted question, with El Nino, volcanic and solar series you supply, then months not yet published.

## What changed since the first run

The first run (definition 0.44.0) took six review rounds; this one took two, because reviews now sort their points into those that change the conclusion and tidies. The judgement calls came early, before anything was written up. A rule that could not decide was refused with three ways on, and the scientist registered an estimate instead of loosening the bar. The simulation is seeded. The approvals are two short commands that ask y/N. What a scientist reads is in plain words.

## What this run showed about the factory

The flow held. A scientist would also notice, at 0.48.0:

- The early answers had no place to be recorded; the difference that matters was recorded only after a review, as a judgement call.
- Tidies cannot go into an attached finding: an approving review still forced a new version and review, and the last five tidies sit in the request to sign off, not the finding.
- The dry run wrote a data file inside the study, and the validator found it only at the end, saying INVALID after the close.
- The request to register gives an "estimate so far" (0.3365) that is not the preliminary result's, and shows the change from rule to estimate only near its end.
- The overclaiming check flags numbers the tool itself wrote into the finding.

Fixed since, in 0.48.1: the proposal's heading no longer says "wait for it" of a release that may be out; the skill that proposes the hold-out data asks for the product's versions in the source's own notes and scripts; the simulation check no longer prints "pass" when the rule misses its criteria; the finding's required sentence says the hold-out data was unblinded; the unblinding's report answers in this machine's words; and status gives the fit note the hand-over carried.

For the reference, see [For scientists](FOR-SCIENTISTS.md); for each word beside the factory's name, [the words](WORDS.md).
