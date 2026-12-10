# One study, as a conversation

The science factory is a set of tools and AI agents that take a question about data from exploring to a signed finding. The agents (coordinating, analyst, review and curating, and the writer for the paper) do the work; you make the decisions, register the plan before the data that will check it is seen, and sign off the result. For the reference, see [For scientists](FOR-SCIENTISTS.md).

> **What this is.** A demonstration of the factory's real tools, played again on 9 December 2026 on one Linux machine, on a real question and real public data: monthly global temperature anomalies, the GCAG and GISTEMP series of the datasets/global-temp package. Every number, figure and refusal below is a tool's own, from this run. It is not a finding about the climate; do not cite it.
>
> **Played again, not a first test.** The months held out here (GISTEMP 2017 to 2025) were unblinded by an earlier run of this demonstration, and the session playing this one had read what that gave. Told of that earlier run in a scratch copy of the study, the way a scientist would tell it (its result added to their library as their own work), the factory refuses this hold-out: "this hold-out overlaps working data already analysed [...] Data a work of yours used is working data, already analysed, and cannot check that work's claims". Those words are kept with the exploratory study's fourth note. The study itself was never told, and the demonstration goes on as a first run would, and says so wherever you decide.
>
> **Who played whom.** One session (claude-opus-5-5, with a second taking over from its notes for the curating and the close) played the coordinating agent, the analyst, the writer, the curating agent and the scientist's turns, in the real scientist's words where they exist and otherwise in played words. The reviews and the paper's referee were separate agents on another model (claude-fable-5-2), each started in a fresh context and given only its task file. The person's acts (the registration, the hand-over, the sign-off) were typed outside the agents' sandbox under a placeholder name. The playing session made no search anew: the published works, and the 21 reading notes (one per work a reader read for the paper), are those of the earlier runs, the notes of 8 December, handed in again through the tool, which checked each one's form.
>
> **One departure.** The real scientist's answer to "is it worth testing?" was *try something else first* (take out El Nino, volcanic and solar variation); those series cannot be fetched here, so the scientist here says *worth testing* (the played answer keeps the real scientist's first sentence, on why the question is worth asking).
>
> **Which factory.** The exploring and the first study ran on factory 0.60.1; the second study, the unblinding and everything after ran on 0.62.1, a fix made during this run. Below, "version" is said of three things, and the sentence around it says which: the factory's version, GISTEMP's version (NASA's tables 3 and 4), and the preliminary result's version (it was recorded five times).

A **bold** name opens each turn; quoted blocks are what a tool printed or what stands in the record.

## Before the first turn

Claude set the factory up in a new repository on this one machine and ran the settings check. The agents run in a sandbox that can read your approvals and never write them, so only you can approve ([For scientists](FOR-SCIENTISTS.md) says how to start Claude that way).

In `factory/settings.yaml` the scientist added a section of their own, "What would settle it", to the one-screen result page every study ends with.

## The question

**Scientist (played; the real request, then a sentence for this demonstration):** Does the global surface temperature record show that the rate of warming since about 2010 to 2015 is faster than the rate from about 1970 to 2010, by more than natural year-to-year variation would explain? *(The request goes on with the published claims on both sides, and says everyone, the model included, has seen this record.)* For this demonstration, ask it of the release of 2017-01-21 only, as if it were the newest.

**Claude:** Your question asks what the record shows, with the periods only roughly set, so it starts as an exploratory study: it can end in a preliminary result, never a finding. My fit note, my advice on how well this suits agents:

> **Fits agents, with you steering.** Fitting trends and a change of slope is computation an agent does well and a reviewer can check against output records. The hard parts are judgement: what counts as natural variation (the memory of the noise, El Nino, volcanoes, the sun), how much freedom there is in choosing the break year, and that in the 2017 release the later period is only two to seven years long, so a warm year or two at its end can decide a small test.

Before I analyse anything, two questions only you can answer. What difference in the warming rate would matter to you, and where does that number come from? And is there data you could supply that nobody working on this has looked at?

**Scientist (played; the first sentence is the real scientist's):** A speed-up of at least 0.05 C per decade would matter, about a quarter faster than the earlier rate; below that it is not a change worth acting on. Nothing in this record: everyone has seen it to 2016. In a real study I would bring El Nino, volcanic and solar series, but not for this run.

**Claude:** Recorded in your words as two early answers, before any analysis. The wiki has no page on this record, so the analyst raised a note that one should exist.

## The held-out data, held out

**Claude:** I propose, from metadata only, the GISTEMP months the release of 2026-11-01 adds: 2017-01 to 2025-12, 108 months. The releases' processing scripts are metadata too, and they matter: the 2017 release took GISTEMP from NASA's version 3 table, the 2026 release from version 4, and its GCAG files now hold HadCRUT5, another product, so GCAG is left out. The proposal says what would make it unfair:

> Later releases reprocess earlier months, so only rates can be compared, never levels. GISTEMP changed from NASA's version 3 table to its version 4 table between the two releases, so the later rate and the earlier one come from two versions. Nine years is short, and the warm 2023 and 2024 fall inside it. The model has seen these years in training

Held out from the start: no analysis may read anything dated after 2016, and the working file may not change.

## Exploring, and three judgement calls

**Claude:** Every analysis is logged and sandboxed. The first was refused by the hold-out guard, which reads what an analysis names: "`analyses/shape.py` holds a date past the cut-off of the release held out (2016-12-31): 2017-01-21", the working release's own date in a plot title. Eight analyses in, three judgement calls decided the answer, and they are yours:

- the noise model for the interval: in synthetic runs of 108 months (the length of the held-out data) with noise like the record's, the ARMA(1,1) interval covered the truth 0.861 of the time, the AR(1) one 0.748, against 0.95;
- the line form: one continuous line bending at 2010 gives a change of slope of 0.131 C per decade for GISTEMP, two lines free to jump give 0.336; zero is inside both under ARMA(1,1), outside under AR(1) for the two lines;
- the break: from 1970 at 2010, or later, where the change grows.

**Scientist (played, the words of the run of 2 December):** Trust the ARMA(1,1) one. It is what Foster and Rahmstorf used, the monthly residuals plainly carry memory for several months, and your runs show the AR(1) interval is too narrow. [...] The continuous line at 2010. Nothing physical jumps in 2010, and two free lines let a seven-year segment tilt itself on the last warm years. [...] From 1970 with the break at 2010, as I asked it. Picking a later break after seeing the scan is exactly the bias Beaulieu and colleagues warn about.

**Claude:** Recorded. Version 1 of the preliminary result followed: 0.131 C per decade (95 percent interval -0.167 to 0.428), zero inside. Its proposed test, carried from the earlier run, was a straight line on the held-out months alone against the working release's 1970 to 2009 rate.

## The first independent review, and the test's quantity

**Claude:** A review agent that did none of the work read it in a fresh context. Its verdict:

> **holes-found.** Four major points and nine minor ones. None of the four moves the estimate on the page: the change of 0.131 C per decade at 2010 for GISTEMP, with zero inside its interval, reproduces and holds under every check I ran. The four are about where the reading came from and about what the preliminary result proposes to test

The four: the reading came from earlier runs of this demonstration, and the record could not say what else did (the answer: the scripts, the choices, and one of those runs unblinded these months); the proposed test does not ask your question and is not the quantity explored; it sets a rate from GISTEMP version 4 against one from version 3, which the proposal itself names as unfair; and the interval it turns on covers less than it says. Nothing in the factory compares a proposed test with the calls you answered; only the reviewer could.

I wrote down what was carried from earlier runs as a note, recorded the scripts' unrecorded choices, and put the quantity to you:

> **Which quantity should a test on the held-out months estimate?** [...] In synthetic records with noise like this record's, a change of slope at 2010 fitted on 672 months scatters by 0.054 C per decade with no change put in [...]; the version 1 quantity scatters by 0.146

**Scientist (played):** The continuous line bending at 2010, fitted on the one later release at the test, with its change of slope as the registered estimate, and the same with a bend at 2015 as a registered secondary. [...] one release sets like against like.

**Claude:** That cannot be done, and I should have seen it before asking: the unblinding keeps only the later release's own months after the cut-off, by design, so its GISTEMP version 4 of the months to 2016 cannot come in. The only line from 1970 runs on the working release to 2016-12 joined to the held-out months, two versions meeting at the join. A step of s C between them moves the change of slope at 2010 by 0.824 s (A-015), so a step of 0.05 C would move it by 0.041, nearly your 0.05. Which test, then?

**Scientist (played):** The continuous line bending at 2010, fitted on the working release through 2016-12 joined to the held-out months of the later release [...]. What it costs is that two versions of the record meet at the join, and that is to be said, not hidden: put a step between the versions into the simulation study, and once the months are unblinded fit the whole later release as a variation in the notebook, not registered, to size the version effect like against like.

**Claude:** Recorded. (That variation, run later in the notebook: the whole later release in one GISTEMP version gives 0.15 at 2010, against the registered 0.14 on the joined record.) Ten more analyses were run across these rounds (six before the first question, one before the second, three after the second review), among them the scan carried to a break at 2015:

![The change of slope against the break year, 2005 to 2015, for GCAG and GISTEMP, with the AR(1) band (darker) and the ARMA(1,1) band (lighter), the change rising from near zero at 2005 to above 1 at 2015, and the scientist's 0.05 dashed.](walkthrough/break-scan.png)

*Move the break later and the change grows while its band widens. Ending the record a year earlier, in 2015-12, the change at 2010 is -0.001 for GISTEMP (GCAG's is 0.058): one year carries GISTEMP's sign.*

The same reviewer, resumed on version 3 of the preliminary result, found two more major points: the test was still chosen by a session that knew what an unblinding of these months gave, and the join of two GISTEMP versions rested on a premise the factory's words do not bear out. The first I could only answer by telling the factory the truth: in a scratch copy, the earlier run's result was seeded as your own work and its dataset confirmed, and the factory refused the same hold-out in the words quoted in the box above. That refusal is now the evidence of the exploratory study's fourth note.

## A slip, and three refusals

**Claude:** The fourth note was mine, recorded under the coordinating agent's name; raising a note is the analyst's work. The tool took it, and from then on the coordinating agent counted as having done part of the exploring. It cost three refusals, one after another: two here, the third at the hand-over below.

The review of version 4 of the preliminary result, by the reviewer the coordinating agent had named:

> REFUSED: agent:review was named as a reviewer by agent:coordinating, who did part of this exploratory study; a reviewer is named by someone who did none of it

Naming the same reviewer again, by your own command:

> REFUSED: agent:review is already named as a reviewer of this exploratory study

So a reviewer whose naming was spoiled cannot be named again by anyone, and nothing warned when the slip was made. The way on was a second reviewer in fact, a new agent named by you:

> reviewer named (exploring): agent:review-2. Preliminary result version 4 was recorded before this, so agent:review-2 can review the next version, not that one

Version 5 of the preliminary result was recorded with the six minor points of the review that could not be recorded mended, and agent:review-2 found no holes (seven minor points, four taken by `explore.py correct`). The preliminary result's screen, version 5, in part:

> **The estimate.** 0.131 C per decade: the change of slope at 2010 of the GISTEMP line from 1970, an early look at the quantity to be tested (95 percent interval -0.167 to 0.428), from A-002.
>
> **How strong the evidence is.** Weak. For GISTEMP one year carries its sign: ending at 2015-12 the change is -0.001; GCAG's stays positive, and both turn negative only with the last two years cut.

To see everything that was tried, run `uv run tools/explore.py trail --exploration explorations/EXPLORATION-1` at a terminal:

```
What was tried in EXPLORATION-1, from its log: 18 analyses, 5 figure(s), 11 choice(s), 5 judgement call(s) put to you, 2 early answer(s), 4 note(s) and 2 dead end(s).
```

## Is it worth testing?

**Claude:** That decision is yours. Zero is inside under every noise model, and a test on the joined record can tell a large change from none but not your 0.05 from none.

**Scientist (played; the first sentence is the real scientist's):** Worth confirming in spirit, because whether warming has sped up is a live question with real consequences, and an independent test with its rules fixed before any new data is what the published claims don't have. Test it on the working release joined to the GISTEMP months the later release adds, as a demonstration of that step and not as a test of the idea: these months were unblinded once before, by an earlier run, and whoever plans this knows what came out. Say that wherever I am asked to decide.

**Claude:** Recorded in your words. The third refusal came at the hand-over to a confirmatory study:

> agent:coordinating did the exploring; the hand-over is made by the coordinating agent, which did not

The same slip again. You made the hand-over yourself, by your own command, and the study's first note says why.

## The plan, its rivals, and a refusal

**Claude:** The plan: one continuous line from 1970 bending at 2010, on the working months joined to the held-out months, its change of slope with an ARMA(1,1) interval; secondaries with the bend at 2015 and with a free offset at the join. It names three rivals, each with the range of the estimate it predicts:

> - `slowdown`: Warming slowed after 2010: the slope fell. It predicts the estimate between -0.2 and -0.05 C per decade.
> - `no-change`: The slope did not change at 2010 beyond the difference that matters. It predicts the estimate between -0.05 and 0.05 C per decade.
> - `published-speed-up`: Warming after 2010 runs 50 to 100 percent faster than the 1970 to 2010 rate of 0.18 C per decade, as Hansen and others (2023) forecast from the decline of aerosols. It predicts the estimate between 0.09 and 0.18 C per decade, taken from Hansen et al. (2023) (`hansen2023` in the study's library).

The simulation study ran 1000 synthetic records in each of ten cases, named before the first run: changes of slope from -0.10 to 0.20, a warm end, a step of 0.05 C at the join, a drift. Its seed was drawn by the tool and its criteria fixed before it ran. A rule at your 0.05 was refused:

> REFUSED: rule speed-up-that-matters: the simulation study shows that this rule cannot decide on this data: false-positive rate 0.07 (needs at most 0.05); power 0.00 (needs 0.80). The criteria were fixed before the simulation ran, and they are not moved to what it measured. Three ways on: register an estimate instead [...]; wait for more data [...]; or stop [...]. Nothing was written

**Scientist (played):** Register an estimate. Waiting still leaves the test unable to tell my 0.05 from none, and the adjusted question needs series this machine cannot fetch. An estimate fixed in advance, read beside 0.05, is honest about how little the joined record can say.

**Claude:** A rule gives a verdict against a bar fixed in advance; an estimate gives the number and its interval with no verdict. An estimate's one criterion is interval coverage at least 0.90, the usual value, over all ten cases, hard cases included. It passed without a change of cases or criterion.

The first study's request to register the plan holds a table of how often the design would rule each rival out, and says what it cannot tell apart:

> **This design cannot tell `slowdown` from `no-change`:** with `slowdown` true, the simulation study rules `no-change` out in only 0.01 of its records, and with `no-change` true, `slowdown` in only 0.13, short of the factory's usual value for power, 0.80.
>
> **This design cannot tell `no-change` from `published-speed-up`:** with `no-change` true, the simulation study rules `published-speed-up` out in only 0.13 of its records, and with `published-speed-up` true, `no-change` in only 0.26, short of the factory's usual value for power, 0.80.

## Registering the plan, and a fault at the unblinding

**Claude:** The first study's request to register the plan is ready. Its first line (the second study's says the same):

> **What the model may already know.** The model knows this public record and roughly how warm the years after 2016 were, and the session that plans this study has read what an earlier run's unblinding of these same months gave, so this is a replay of the confirmatory step and not a test of the idea.

If you agree, run `uv run tools/sf.py register` in a terminal of your own, not in my session.

*The scientist typed it outside the sandbox and answered y (played). Then the unblinding:*

> the local registration does not check out: library. Held-out data is unblinded in local mode only on a registration `approved on this machine`. Nothing was unblinded and the unblinding is not used up

**Claude:** That was a fault of the tool, not of your registration. Since factory 0.53.0, which first bound the study's library (the published works it relies on, each with its passages) in the request, the check left the library out of the request's side only, so every study whose request binds a library was refused at a local unblinding. The earlier runs of this demonstration had no library at that point, so none met it. The fix is factory 0.62.1, with a self-test that failed before it. A registered study stays bound to its factory, so the fix could not reach the first study: it was withdrawn with nothing unblinded, the factory updated by your command, and STUDY-2 started from the same hand-over with the same plan. Its simulation study, on a new seed, covered 0.921, 0.924 and 0.921 for the three estimates over all ten cases:

![The second study's simulation study. Left: how often the 95 percent interval of the change at 2010 covers the change put in, for each of the ten cases, all to the right of the usual criterion of 0.90. Right: the estimates of 1000 synthetic records with no change put in, centred near 0.02, and with a 0.05 C step at the join, shifted to near 0.06.](walkthrough/simulation-study.png)

*Right: a step of 0.05 C between the GISTEMP versions at the join, with no change of slope, moves the estimate about as far as the difference that matters.*

Its request says the same two things on its own seed: the design cannot tell `slowdown` from `no-change` (0.01 and 0.14) nor `no-change` from `published-speed-up` (0.15 and 0.29).

**Scientist (played):** Yes, the same plan again. Nothing was opened, so nothing is lost but the time.

*The scientist registered STUDY-2:*

> Approve? [y/N] **y** *(played)*
> Recorded on this machine (standing: approved on this machine). The agent's sandbox here is the kernel's (Landlock (Linux)), so the agent could not have made it.
> [...]
> The plan is registered: the plan and its code are fixed on this machine. Once the study and acts/ are in a commit (the agent may make it), the held-out data can be unblinded once.

## The unblinding

**Claude:** I committed the study and your approval, then ran `sf.py unblind`; it needs no further approval, because registering the plan approved it. It fetched the release of 2026-11-01 at a fixed commit and kept 108 GISTEMP months:

> Unblinded: the held-out data (test `held-out`) was unblinded once (unblinding 1). The estimate registered in advance: change-2010 0.14 (95 percent interval 0.03 to 0.26), change-2010-offset 0.19 (95 percent interval -0.04 to 0.42), change-2015 0.22 (95 percent interval 0.05 to 0.39). The release after 2016-12-31: 2017-01 to 2025-12.

The fix holds: a study with a library unblinded on its local registration. The result page holds each rival to the interval:

> - *slowdown*: [...] It predicts -0.2 to -0.05 C per decade: ruled out by this record at the 95 percent level.
> - *no-change*: [...] It predicts -0.05 to 0.05 C per decade: still standing.
> - *published-speed-up* (from hansen2023): [...] It predicts 0.09 to 0.18 C per decade: still standing.

## The review of the finding: a block

**Claude:** A third review agent, in a fresh context, read the finding and the page:

> **Verdict: block.** One point could change what the finding concludes: the last 31 held-out months carry the estimate, and the finding and the page do not say so. Eight points are minor. The registered numbers themselves are right: every one is in an output record, and all three commands give the same output records again.

Cut at 2023-05, the same method gives 0.07 (-0.07 to 0.20). I built the notebook and ran the checks there, after the unblinding and not registered: the last 31 months carry 0.55 of the estimate, and with an end of that size and no change put in, the plan's simulation covers no change far less often than 95 percent (0.64). The finding was attached again, revised; its second paragraph now begins:

> **What it rests on.** More than half of it rests on the last 31 held-out months, 2023-06 to 2025-12. With the held-out months cut at 2023-05 the change is 0.07 (95 percent interval -0.07 to 0.20): zero is inside, and the interval reaches the range of a slowdown. [...] So the interval covers far less than it says if the end of this record is a warm excursion, and the line below that rules out a slowdown holds by this record as registered and is not robust to its end.

The same reviewer reviewed it again: "**Verdict: approve.** The point that blocked the first finding is answered", with four minor points, one of which measured the end from the no-change line instead: 0.44, now in the notebook. A minor point enters a finding only with a new version and review, so they went beside it into the request to sign off.

## The sign-off

**Claude:** The request to sign off begins with the result page:

> **The estimate.** The change of slope at 2010 of the line from 1970: 0.14 C per decade (95 percent interval 0.03 to 0.26); an estimate registered in advance, with no verdict.
>
> [...]
>
> More than half of this estimate rests on the last two and a half years of the record: without them zero is inside the interval. Under an end that warm the interval covers far less than it says, so the slowdown is ruled out as registered, not robustly. A replay, not a test: this study's planner had read an earlier unblinding of these months.
>
> [...]
>
> **What would settle it** *(your section)*. The whole later release fitted in one version, to size the join; the adjusted question; and months no run has unblinded, from 2026 on.

Signing off means a true record of an estimate fixed in advance and what it gave, not a claim about warming. If you agree, run `uv run tools/sf.py sign-off`.

*The scientist typed it outside the sandbox:*

> Sign off? [y/N] **y** *(played)*
> Recorded on this machine (standing: approved on this machine). [...]
> result page refreshed with the standing of the sign-off: RESULT.md
> Signed off on this machine: the finding finding/027-finding.md.

(The 027 is the number of events in the study's log when the finding was attached, not a count of findings.)

## On request: a notebook

**Scientist (played, for this page):** Fit the whole later release in one GISTEMP version, as I asked, to size the join.

**Claude:** `sf.py notebook` built a marimo notebook in `notebooks/STUDY-2/`, outside the study. Its first cell, "Reproduce the registered result", runs the registered analysis in a copy of the study and stops if the number differs. Your cell sits under "Not registered", and a rebuild kept it ("built again: kept 1 cell(s) of yours, each where it stood"). As `marimo run` shows it:

![The notebook as the scientist sees it: under "Reproduce the registered result", the sentence that the registered analysis gives 0.14 (0.03 to 0.26), the registered number; the section headed Not registered; and the scientist's cell: the whole later release in one version gives 0.15 at 2010 (0.03 to 0.27), and GISTEMP version 4 minus version 3 over their common months is -0.003 C on average.](walkthrough/notebook-variation.png)

Not registered and changing nothing: the join of two GISTEMP versions moves this estimate little.

## On request: the paper

**Scientist (played, for this page):** Now the paper. Use the routine for the literature: the paper's argument rests on what its works say, so each should be read by a reader of its own and the notes checked before I confirm them.

**Claude:** The routine is an opt-in sequence of agent steps for the literature: one reader per work that will carry a claim in the paper, then how the published results divide, then your word on the notes. First the writer added the 26 works the earlier searches found to the six the study began with, 32 in all. Of these, 21 carry a claim, so the routine started 21 readers. Those works were read on 8 December, so the 21 notes of that day were handed in again through the routine's own `done`; the tool accepted all 21, checking each one's form. Then all 32 were placed (data, method, prior results, assessments), each with what it concludes and its passage.

**Scientist (played):** Yes, all thirty-two as placed, with what each concludes and its passages. Hold the text to three things: Foster and Rahmstorf's numbers are of the adjusted series, not of what we estimate; Samset's two findings are cited together; and nothing is set beside our change of slope as the same quantity unless it is one.

**Claude:** The writer planned three figures: the series with its line, the estimate beside no change and 0.05, and the estimate with the later data ended at each year from 2019 to 2025.

**Scientist (played):** Yes to all three. Lead with what the estimate rests on: the third figure is the one a reader must see, so keep it.

**Claude:** `sf.py` drew each from its records alone. The writer then wrote an AGU letter from the fact sheet (the numbers, figures and your decisions, drawn from the record). The citation check held every sentence that credits a work against the passage it relies on, and caught one: a sentence crediting Rantanen and Laaksonen (2024) with "internal variability alone", where their passage says internal variability together with the steady rise in greenhouse gas forcing. It was rewritten. The Introduction and the Discussion are yours; you made three paragraphs your own (the replay said in the Introduction, a claim no record held taken out of the Discussion, the Use of AI paragraph).

The draft went to a referee, an agent in a fresh context using the skill `referee-a-paper-draft` (20 of the 27 cited works confirmed at a page it fetched, 2 not reachable, 5 data citations not read; the numbers recomputed with its own code). Its verdict was major revision, on three points: the title, abstract and conclusions claimed an estimate fixed before the later years were read, where the record says an earlier run had read them and the quantity was changed twice; the abstract's coverage was not measured like against like; and the Results and Discussion leaned toward no change. The writer answered the three with the skill `answer-the-referee`, the Discussion's part in your round, and the response beside the draft; the title and abstract now say the replay, and the coverage is given like for like, 0.44 first. The next draft, the writer's fifth version of its text (the referee read the fourth), on its first page:

![Page 1 of the fifth draft: the title "Replayed rather than tested, the change of slope of NASA's temperature record at 2010, estimated on nine later years that an earlier run had already read", the stamp, three Key Points (the replay, 0.14 with its interval, more than half resting on the 31 months from June 2023) and the abstract, which gives the coverage 0.44 measured from the straight line.](walkthrough/paper-page.png)

And Figure 2 as it stands in that draft:

![Figure 2 of the fifth draft: the change of slope at 2010 (0.14, 0.03 to 0.26), the two secondaries (0.22 at 2015; 0.19 with a free offset), and the change with the later data ending in May 2023 (0.07, -0.07 to 0.20, labelled not preregistered), beside no change and 0.05.](walkthrough/paper-figure.png)

Not answered: two of the referee's fifteen findings (the Introduction's argument, left to you; what the months in hand say of the end, which needs analyses not run) and most of its 34 flagged lines. Left for the next round, listed: the stamp on the first page and the Author Contributions, which the tools write from the record's names; references added without their journals; the rivals' ranges, which a figure plan cannot draw from a list. No referee has read this draft. Nobody approves or signs it; it stays outside the record.

## Curating, and the close

**Claude:** The curating agent sent each of the seven open notes (the exploratory study's four and the second study's three; the withdrawn study's two stay with it) where it belongs: six of them into four drafted pages for your queue (the releases change the products behind the record; a study played again is not a first test of its held-out months; the last warm months of a short window can carry a change of slope; published tests differ in whether the break year is chosen and in the noise model), and one declined as about this study alone. `knowledge.py check-drafts` passed, and `waiting.py` lists the four as waiting on you. I closed the study, and `sf.py status` now says:

> STUDY-2: closed, as finding signed.
> The registration of the plan: approved by you, on this machine (local).
> The sign-off: approved by you, on this machine (local).
> [...]
> Open notes: none.

Next, if you want: post the checksums `register` and `sign-off` printed somewhere that keeps dates; and for a test that could decide, the adjusted question with series you supply, on months no run has unblinded, from 2026 on.

For each word and what a paper says, see [the words](WORDS.md).
