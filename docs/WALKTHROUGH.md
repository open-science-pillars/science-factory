# One study, as a conversation

> **What this is.** A demonstration played through the factory's real tools (factory version 0.49.0, on one machine running Linux) on a real question and real public data: monthly global temperature anomalies from GCAG and GISTEMP. Every number, figure and refusal below is a tool's own; the published works came from a real web search. The scientist's turns were played, in the real scientist's words where the real study has them, and are marked; every approval was made under a placeholder name, `human:throwaway-placeholder`. It is not a finding about the climate; do not cite it.
>
> **The held-out data.** The working data was the release of 2017-01-21, treated as the newest. The months later releases add were chosen from metadata only, held out before the first analysis, and unblinded once, after the plan was registered. **The honest limit:** the model knows roughly how warm those years were; they were unopened by this work, not unknown to the model.
>
> **Two departures.** The real scientist's answer to "is it worth testing?" was *try something else first* (take out El Nino, volcanic and solar variation); those series cannot be fetched here, so this run played *worth testing*. And no fresh context could be started for the reviews, so the model that did the work wrote them under the reviewer's name: they reran every analysis and checked every number, but they are not independent. On your machine each review is a fresh agent that did none of the work.

A **bold** name opens each turn; quoted blocks are what a tool printed or wrote.

## Before the first turn

Claude set the factory up in a new repository on this machine and ran the settings check. Every agent command ran through the launcher, so the kernel (Landlock) kept the agents out of this machine's record of approvals. On your laptop you start Claude itself through it: `uv run factory/harnesses/local/sandboxed.py -- claude`.

Under `outputs` in `factory/factory.yaml` the scientist added a section of their own to the result page, "What would settle it".

## The question

**Scientist (played; the real request):** Does the global surface temperature record show that the rate of warming since about 2010 to 2015 is faster than the rate from about 1970 to 2010, by more than natural year-to-year variation would explain? *(The request goes on with the published claims on both sides, and says everyone, the model included, has seen this record.)* For this demonstration, ask it of the release of 2017-01-21 only, as if it were the newest.

**Claude:** Your question asks what the record shows, with the periods only roughly set, so it starts as exploring: it can end in a preliminary result, never a finding. My fit note:

> **Fits agents, with you steering.** Fitting trends and a change of slope is computation an agent does well and a reviewer can check against output records. The hard parts are judgement: what counts as natural variation (the memory of the noise, El Nino, volcanoes, the sun), how much freedom there is in choosing the break year, and that in the 2017 release the later period is only two to seven years long, so a warm year or two at its end can decide a small test.

It also says what the model may already know: this record, the debate, and roughly how warm the years after 2016 were. It is advice; it blocks nothing. Before I look at anything, two questions only you can answer. What difference in the warming rate would matter to you, and where does that number come from? And is there data you could supply that nobody working on this has looked at?

**Scientist (played; the first sentence is the real scientist's):** A speed-up of at least 0.05 C per decade would matter, about a quarter faster than the earlier rate; below that it is not a change worth acting on. As for data: nothing in this record, everyone has seen it to 2016. In a real study I would bring El Nino, volcanic and solar series, but not for this run.

**Claude:** Recorded in your words, before any fit.

## What is published

**Claude:** Before looking, I read what is published; among it:

- Foster and Rahmstorf (2026), [Global Warming Has Accelerated Significantly](https://publications.pik-potsdam.de/pubman/item/item_34119): with El Nino, volcanic and solar influences removed, acceleration at over 98 percent confidence.
- Beaulieu and others (2024), [A recent surge in global warming is not detectable yet](https://eprints.lancs.ac.uk/id/eprint/224211): no change in rate beyond the 1970s in most records.
- Foster and Rahmstorf (2011), [Global temperature evolution 1979 to 2010](https://climate.fas.harvard.edu/sites/projects.iq.harvard.edu/files/climate/files/fosterrahmstorf_2011_globaltempevolution.pdf): the noise is not AR(1); trend errors widened with ARMA(1,1).

The knowledge base has no page on this record, so I raised a note that one should exist.

## The held-out data, held out

**Claude:** I propose, from metadata only (never a value), the GISTEMP months later releases add: 2017-01 to 2025-12, nine years, from the release of 2026-11-01. The releases' own processing scripts are metadata too, and they say something that matters: the 2017 release took GISTEMP from NASA's version 3 table, the 2026 release from version 4, and its GCAG is now HadCRUT5, another product.

What would make it unfair: compare rates, never levels; the two rates will come from two versions of GISTEMP; nine years is short, and the warm 2023 and 2024 fall inside it. You approve this when you register the plan. Held out now:

> started EXPLORATION-1 (exploring). Held out (the held-out data, held out): a new release, next-monthly-update, after the cut-off 2016-12-31, with 1 working file(s) bound by checksum.

## Exploring, and three judgement calls

**Claude:** Every analysis is logged and runs inside the sandbox. One was refused: its plot title named the working release by its date, 2017-01-21, which is past the cut-off. Eight analyses in, three choices decided the answer, and they are yours. The first:

> **Which model of the year-to-year noise should the preliminary result, and any test after it, trust for the interval of the change in the warming rate?** [...] With the break at 2012, 2013 or 2014, inside your about 2010 to 2015, the AR(1) interval lies wholly above zero for both sources (A-003) and the ARMA(1,1) one never does. In synthetic runs of 108 months, the ARMA(1,1) interval covered the true rate 0.861 of the time and the AR(1) one 0.748, against 0.95 (A-008).

The options: ARMA(1,1), the widest; AR(1); or least squares on annual means. Look at the scan first.

![The change of slope against the break year, 2005 to 2014, for GCAG and GISTEMP, with the AR(1) band (darker) and the ARMA(1,1) band (lighter), which holds zero at every break; the scientist's 0.05 dashed.](walkthrough/break-scan.png)

*Move the break later and the change grows while its band widens.*

**Scientist (played):** Trust the ARMA(1,1) one. It is what Foster and Rahmstorf used, the residuals carry memory for months, and your runs show the AR(1) interval is too narrow. Keep the other two beside it, and say that even ARMA(1,1) covers less than it claims on nine years.

**Claude:** Recorded. The line form: one continuous line bending at 2010 gives a change of 0.131 C per decade for GISTEMP; two separate lines, free to jump at 2010, give 0.336. Zero is inside both under ARMA(1,1).

**Scientist (played):** The continuous line at 2010. Nothing physical jumps in 2010, and two free lines let a seven-year segment tilt itself on the last warm years. Show the two-line numbers beside it.

**Claude:** And where the periods meet: the change runs from 0.020 at a break in 2005 to 0.792 at 2014.

**Scientist (played):** From 1970 with the break at 2010, as I asked it. Picking a later break after seeing the scan is exactly the bias Beaulieu and colleagues warn about. Keep the scan in the result so a reader sees how much it moves.

## The preliminary result

**Claude:** The tool put one screen at the top of the preliminary result. In part:

> **The estimate.** 0.131 C per decade (change of the GISTEMP warming rate at 2010, from 1970, ARMA(1,1) interval) (95 percent interval -0.167 to 0.428), from A-002.
>
> **What could change the conclusion.**
> - Whether the speed-up is real or matters: a rate from the 108 held-out months scatters by 0.146 C per decade, about three times the 0.05 you named, so a test there will likely be unable to decide.
>
> **What would settle it** *(your section)*. The adjusted question (El Nino, volcanic and solar variation taken out), or many more years than nine.

If you want to see what was tried, `explore.py trail` prints it from the log, at a terminal:

```
What was tried in EXPLORATION-1, from its log: 9 analysis(s), 4 figure(s), 4 choice(s) and 1 dead end(s).
    #  what      which                       in plain words
    1  dead end  -                           an analysis refused at the sandbox: `analyses/shape.py` holds a date past the cut-off ...
   10  analysis      A-003                    scan.py: ran; how the change of rate moves with the break year, 2005 to 2014 ...
```

It lists analyses, figures, choices and refusals; your answers are in the preliminary result, not in the trail.

## One review

**Claude (after the review):** Every number matched its output record; one analysis could not be rerun, because I had changed its script in place. Nothing changes the conclusion. Of six minor points I took one; four need a new version, so I tell you them: the residuals' own memory gives a somewhat narrower interval than ARMA(1,1), zero still inside; the synthetic noise may overstate 0.146 a little; from 1980 the AR(1) interval for GCAG just excludes zero; the cautions your request names were not read. The sixth, a wrong word in a recorded choice, cannot be corrected.

## Is it worth testing?

**Claude:** That answer is yours. Zero is inside under every noise model and both line forms, and a test on nine later years is likely unable to decide. Options: test it on the later GISTEMP months; explore the adjusted question first, which this machine cannot fetch; or stop. Please look at the figures first.

**Scientist (played; the first sentence is the real scientist's):** Worth confirming in spirit, because whether warming has sped up is a live question with real consequences, and an independent test with its rules fixed before any new data is what the published claims don't have. Test it on the GISTEMP months the later releases add, knowing it will most likely come out unable to decide; I would rather know that than not test it.

**Claude:** Recorded in your words; nothing is used up on it. The preliminary result goes to a confirmatory study, STUDY-1.

## The plan, the simulation study, and a refusal

**Claude:** The plan: a straight line on the 108 new GISTEMP months alone, minus the working release's 1970 to 2009 rate, both widened by your ARMA(1,1); a speed-up claimed if the whole 95 percent interval lies above 0.05, ruled out if wholly below. A dry run of the fetch reproduced the working release's file and estimate. The simulation study ran 1000 synthetic records per case, a warm end like a strong El Nino among them, its seed drawn once by the tool and its criteria fixed at the usual values before it ran. Then I asked for the request to register the plan:

> REFUSED: rule excess-rate: the simulation study shows that this rule cannot decide on this data: false-positive rate 0.12 (needs at most 0.05); power 0.01 (needs 0.80); interval coverage 0.86 (needs 0.90). The criteria were fixed before the simulation ran, and they are not moved to what it measured. Three ways on: register an estimate instead [...]; wait for more data [...]; or stop [...]. Nothing was written

Plainly: with nine years the rule would almost never rule out a speed-up that is not there; the factory asks for 80 times in 100. Moving the bar is not one of the three ways on.

**Scientist (played):** Register an estimate. Waiting still leaves the spread well above 0.05, and the adjusted question needs series this machine cannot fetch. An estimate fixed in advance, read beside 0.05, is honest about how little nine years can say.

**Claude:** Done. Its one criterion is interval coverage at least 0.90, the usual value; the simulation measured 0.908 at its lowest case, and 0.862 with a warm end.

![Left: how often the 95 percent interval covers the excess put in, case by case, against the criterion of 0.90; the two warm-end cases fall short. Right: the estimates of 1000 synthetic records with no speed-up, with 0.05 marked.](walkthrough/simulation-study.png)

*Right: with no speed-up at all, the estimate lands anywhere from about -0.4 to 0.5. Your 0.05 sits in the middle.*

Is the held-out data I proposed fair to the question?

**Scientist (played):** Fair for GISTEMP, by rate and not level; GCAG is rightly left out now that it is HadCRUT5. The version change from 3 to 4 is a real caveat, so put it first. I know roughly how warm those years were, and so does the model, so this tests the procedure more than the world.

## Registering the plan

**Claude:** The request to register the plan is ready (`studies/STUDY-1/registration-request/EVIDENCE.md`). Its top:

> **What you are deciding.** Estimate so far (data already seen): 0.3365 C per decade (95 percent interval -0.1922 to 0.8651). Whether to register the plan of STUDY-1 [...] Registered, its held-out data is unblinded once: an estimate registered in advance, no verdict.
>
> **What the agent recommends, and why.** **Approve** (the agent's view, not the decision). An estimate fixed in advance; its checks passed.

(That "estimate so far" is the method on the release's own months 2010 to 2016, not the preliminary result's 0.131.) Below it are your answers, in your words. If it is yours, run this in a terminal of your own, not in my session:

```
uv run tools/sf.py register
```

Inside my sandbox it refuses: "this machine's record of approvals cannot be written here (Permission denied)".

*The scientist types it outside the sandbox:*

> You act as throwaway-placeholder (from git's user.email).
> Approve? [y/N] **y** *(played)*
> Recorded on this machine (standing: approved on this machine). [...]
> The plan is registered: the plan and its code are fixed on this machine. Once the study and acts/ are in a commit (the agent may make it), the held-out data can be unblinded once.

## The unblinding

**Claude:** Registered and committed. The unblinding ran once: it fetched the release of 2026-11-01 by its commit and kept the 108 GISTEMP months 2017-01 to 2025-12.

> Unblinded: the held-out data (held-out) was unblinded once (unblinding 1). The estimate registered in advance: excess-rate 0.2552 (95 percent interval -0.1329 to 0.6433).

Plainly: the nine later years warm at about 0.44 C per decade against 0.18 for 1970 to 2009.

## The finding, and the result page

**Claude:** I wrote the finding from the output records only. Its headline:

> The excess rate of the 108 GISTEMP months that later releases add after the release of 2017-01-21, over the 1970 to 2009 rate of that release, is 0.26 C per decade (95 percent interval -0.13 to 0.64). This is an estimate registered in advance: the plan fixed what would be estimated, how, and how it would be reported before the held-out data was unblinded, and it gives no verdict.

Then the result page, `studies/STUDY-1/RESULT.md`. The tool fills its numbers and standing from the record; I wrote only the plain words, in 234 of your 250:

> **The estimate.** 0.2552 C per decade (95 percent interval -0.1329 to 0.6433); an estimate registered in advance, with no verdict.
>
> **How it stands.** Not signed off yet. The registration of the plan: approved by you, on this machine (local).
>
> A demonstration of the factory, not a real study. Nine more years of GISTEMP warmed faster than the earlier decades in point estimate, but the interval holds a slowdown, no change, the 0.05 that would matter and a speed-up several times larger: nine years cannot tell them apart.
>
> **What could change the conclusion.**
> - The two warm years at the end of the window are inside it: in the simulation study a warm end like theirs raised the estimate by about 0.12 C per decade with no speed-up put in.
> - The earlier rate and the later rate come from two versions of GISTEMP, so a change of version is not ruled out as part of the excess.
> - El Nino, volcanic and solar variation is treated as noise: the adjusted question is not asked.
>
> **What would settle it** *(your section)*. The adjusted question with El Nino, volcanic and solar series, or many more years; and the earlier rate in the newer version.

The page refuses a year or version number that no output record holds, so it says them in words; it has no figure, because the unblinding drew none.

The reviewer read the finding and the page together and approved, with five minor points: among them, the page gives the tool's four decimals where the finding gives two, and never says what the number is of. A minor point goes into a finding only with a new version and review. Attach a revised one, or sign this one with the five beside it?

**Scientist (played):** Sign this one with the five beside it. None changes what nine years can say. The four decimals and the missing subject are the page's own lines, so they are for whoever maintains the factory.

## The sign-off

**Claude:** The request to sign off is ready (`studies/STUDY-1/sign-off-request/EVIDENCE.md`). It begins with the result page above, then:

> **What you are deciding.** The unblinding's estimate is 0.2552 C per decade (95 percent interval -0.1329 to 0.6433); an estimate registered in advance, with no verdict. Whether to sign off the finding of STUDY-1 [...]
>
> **What the agent recommends, and why.** **Sign off** (the agent's view, not the decision). Review approved; the result page states both caveats.

Signing off means: a true record of an estimate fixed in advance and what it gave, not a claim either way about warming. The command shows "What you are deciding", not the page, so read `RESULT.md` first. If it is yours:

```
uv run tools/sf.py sign-off
```

*The scientist types it outside the sandbox:*

> Sign off? [y/N] **y** *(played)*
> Recorded on this machine (standing: approved on this machine). [...]
> result page refreshed with the standing of the sign-off: RESULT.md
> Signed off on this machine: the finding finding/017-finding.md.

The page now says "**How it stands.** Signed off.", and the finding's first line says the approvals were made on one machine and nobody else has verified them.

## On request: a notebook and a paper draft

**Scientist (played):** I'd like to see how much the last years carry.

**Claude:** `sf.py notebook` built a marimo notebook in `notebooks/STUDY-1/`, outside the study (at 0.49.0 it needed `--out` in local mode; from 0.49.1 the launcher makes that folder). Its first cell reruns the registered analysis and stops if the number differs; it gave the registered number again. Below, a section headed "not registered" is yours. Your variation, the later months ending at each year from 2019 to 2025, as `marimo run` shows it:

![The notebook as the scientist sees it: one sentence saying the registered analysis, rerun, gives 0.26 C per decade (95 percent interval -0.13 to 0.64), the registered number; the section headed Not registered; the rerun's output record as a table; and the scientist's variation, with the two straight lines the excess compares and the excess for each year the window could end, -0.22 if it ended in 2022.](walkthrough/notebook-variation.png)

Not registered and changing nothing: it puts the first caveat in numbers.

`sf.py paper-draft` wrote a draft of the methods and results at 0.49.0; you found it read like a record put into paragraphs. Replayed at 0.50.0 (in /tmp/warming-demo-4, brought up by `factory_update.py`), the tool wrote a fact sheet from the record and the outline of a short letter; the analyst wrote the prose from the fact sheet in the field's words, and the tool refused one line (a sentence that opened with a clause and a colon) until it was rewritten. The draft has key points, a plain-language summary, an abstract, the data and their two versions, the method with its simulation study and why the test became an estimate, the result with three figures (the earlier release, the simulation study, and your variation from the notebook, labelled not preregistered), conclusions, Open Research with the seed and checksums, the use of AI and the contributions from the logs, and a supplement. The Introduction and the Discussion are yours, each with the evidence the record holds for it; about 2000 of the letter's 3000 words are left for them. It cites only the three works the plan read, as author and year:

![The first page of the paper draft at 0.50.0 as pdflatex set it: the draft stamp in the header, the title, the key points, the plain-language summary and the start of the abstract.](walkthrough/paper-draft.png)

It is a draft to edit, the sign-off is on the finding, and a referee pass by the review agent in a fresh context is still to run.

## Curating, and the close

**Claude:** The curating agent turned the note on the missing page into a draft page for your queue, "Releases of the datasets/global-temp record change the products behind them"; `waiting.py` lists it as waiting on you, to accept or not. I closed the study:

> STUDY-1: closed, as finding signed.
> The registration of the plan: approved by you, on this machine (local).
> The sign-off: approved by you, on this machine (local).
> [...]
> The result page: written: RESULT.md, which the review reads with the finding and the request to sign off shows first.
> Open notes: none.

Next, if you want: post the two checksums somewhere that keeps dates; measure the version change as a new study; and for a test that could decide, the adjusted question with series you supply, then months not yet published.

## What changed since the second run

The difference that matters was asked before any fit, and the versions were read from the releases' scripts before the held-out data was proposed, so no review had to catch either. One review of the preliminary result, minor points only. The simulation study says "does not meet the plan's criteria", not "pass". New at 0.49.0: the one screen on the preliminary result, the result page reviewed with the finding and refreshed at the sign-off, the trail, the notebook and the paper draft.

## What this run showed about the factory

The flow held. A scientist would also notice, at 0.49.0:

- The result page gives four decimals, never says what its number is of, shows no figure unless the unblinding draws one, and `sf.py sign-off` does not show it.
- The notebook and the paper draft need `--out` in local mode; the paper draft's BibTeX puts summaries in titles.
- The early answers still have no place of their own, and a finding still cannot take a review's minor points.
- The request to register opens with an "estimate so far" (0.3365) that is not the preliminary result's, and shows the change from rule to estimate only near its end.
- The dry run's refetched file makes the validator say INVALID, and nothing in the flow runs it; here it was run by hand and put right with a `.gitignore`.

Fixed at 0.49.1, the round after this run: the numbers at the digits their interval supports, the page saying what its estimate is of and taking years and versions, a figure or a line saying there is none, `sf.py sign-off` showing the page first, the default folders of the notebook and the paper draft, the BibTeX fields, the trail's calls and wrapping, a place for early answers, the preliminary result as the estimate so far, and the dry run's data file caught when written.

Fixed at 0.50.0, the paper draft: a fact sheet from the record, the prose in the field's words and checked against it, the whole outline with the Introduction and Discussion left to you, a venue setting, figures, and a referee pass in a fresh context.

For the reference, see [For scientists](FOR-SCIENTISTS.md); for each word beside the factory's name, [the words](WORDS.md).
