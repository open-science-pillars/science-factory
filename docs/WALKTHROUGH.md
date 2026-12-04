# One study, as a conversation

The science factory is a set of tools and AI agents that take a question about data from exploring to a signed finding. The agents (coordinating, analyst, review and curating, and the writer for the paper) do the work; you make the decisions, register the plan before the data that will check it is seen, and sign off the result. For the reference, see [For scientists](FOR-SCIENTISTS.md).

> **What this is.** A demonstration of the factory's real tools, on one Linux machine, on a real question and real public data: monthly global temperature anomalies, the GCAG and GISTEMP series of the datasets/global-temp package. Every number, figure and refusal is a tool's own, and the published works came from a real web search. The scientist's turns were played, in the real scientist's words where they exist; in the paper's part an agent stood in for the scientist in its own words, and the paper says so. It is not a finding about the climate; do not cite it.
>
> **The held-out data.** The working data is the release of 2017-01-21, treated as the newest. The months later releases add were held out before the first analysis and unblinded once, after the plan was registered. **The honest limit:** the model knows roughly how warm those years were, and two of the papers read before any analysis report on them; the held-out years were unseen by this work's analyses, not unknown to the agents that planned them.
>
> **Two departures.** The real scientist's answer to "is it worth testing?" was *try something else first* (take out El Nino, volcanic and solar variation); those series cannot be fetched here, so the scientist here says *worth testing*. And no separate agent session could be started for the reviews, so the model that did the work wrote them under the reviewer's name: they checked every number, but they are not independent (the paper's three referees, later, were each an agent in a fresh context). On your machine each review is an agent that did none of the work.

A **bold** name opens each turn; quoted blocks are what a tool printed or wrote.

## Before the first turn

Claude set the factory up in a new repository on this one machine and ran the settings check. The agents run in a sandbox that can read your approvals and never write them, so only you can approve ([For scientists](FOR-SCIENTISTS.md) says how to start Claude that way).

In `factory/factory.yaml` the scientist added a section of their own, "What would settle it", to the one-screen result page every study ends with.

## The question

**Scientist (played; the real request):** Does the global surface temperature record show that the rate of warming since about 2010 to 2015 is faster than the rate from about 1970 to 2010, by more than natural year-to-year variation would explain? *(The request goes on with the published claims on both sides, and says everyone, the model included, has seen this record.)* For this demonstration, ask it of the release of 2017-01-21 only, as if it were the newest.

**Claude:** Your question asks what the record shows, with the periods only roughly set, so it starts as an exploratory study: it can end in a preliminary result, never a finding. My fit note, my advice on how well this suits agents:

> **Fits agents, with you steering.** Fitting trends and a change of slope is computation an agent does well and a reviewer can check against output records [what each run wrote, with its code and inputs]. The hard parts are judgement: what counts as natural variation [...], how much freedom there is in choosing the break year, and that in the 2017 release the later period is only two to seven years long [...].

It also says the model may already know this record, the debate, and roughly how warm the years after 2016 were. Before I analyse anything, two questions only you can answer. What difference in the warming rate would matter to you, and where does that number come from? And is there data you could supply that nobody working on this has looked at?

**Scientist (played; the first sentence is the real scientist's):** A speed-up of at least 0.05 C per decade would matter, about a quarter faster than the earlier rate; below that it is not a change worth acting on. As for data: nothing in this record, everyone has seen it to 2016. In a real study I would bring El Nino, volcanic and solar series, but not for this demonstration.

**Claude:** Recorded in your words as two early answers, before any analysis.

## What is published

**Claude:** Before analysing, I read what is published; among it:

- Foster and Rahmstorf (2026), [Global Warming Has Accelerated Significantly](https://publications.pik-potsdam.de/pubman/item/item_34119): with El Nino, volcanic and solar influences removed, acceleration at over 98 percent confidence.
- Beaulieu and others (2024), [A recent surge in global warming is not detectable yet](https://eprints.lancs.ac.uk/id/eprint/224211): no change in rate beyond the 1970s in most records.
- Foster and Rahmstorf (2011), [Global temperature evolution 1979 to 2010](https://climate.fas.harvard.edu/sites/projects.iq.harvard.edu/files/climate/files/fosterrahmstorf_2011_globaltempevolution.pdf): the noise is not AR(1); trend errors widened with ARMA(1,1).

The first two report on the years after 2016, the years held out below; I read them for method, and what they conclude about those years is part of the honest limit. The wiki has no page on this record, so I raised a note that one should exist.

## The held-out data, held out

**Claude:** I propose, from metadata only, the GISTEMP months later releases add: 2017-01 to 2025-12, nine years, from the release of 2026-11-01. The releases' own processing scripts are metadata too, and they say something that matters: the 2017 release took GISTEMP from NASA's version 3 table, the 2026 release from version 4, and the package's GCAG column now holds HadCRUT5, another product.

What would make it unfair: compare rates, never levels; the two rates will come from two versions of GISTEMP; nine years is short, and the warm 2023 and 2024 fall inside it. You approve it when you register the plan. Held out now:

> started EXPLORATION-1 (exploring). Held out: a new release, next-monthly-update, after the cut-off 2016-12-31, with 1 working file(s) bound by checksum.

Plainly: no analysis may read anything dated after 2016, and the working file may not change.

## Exploring, and three judgement calls

**Claude:** Every analysis is logged and sandboxed. The first was refused by the hold-out guard, which reads what an analysis names for held-out dates: its plot title named the working release by its date, 2017-01-21, which is past the cut-off. Eight analyses in, three judgement calls decided the answer, and they are yours. The first:

> **Which model of the year-to-year noise should the preliminary result, and any test after it, trust for the interval of the change in the warming rate?** [...] With the break at 2012 to 2014 the AR(1) interval lies wholly above zero for both sources (A-004) and the ARMA(1,1) one never does. In synthetic runs of 108 months with noise like the record's, the ARMA(1,1) interval covered the true rate 0.861 of the time and the AR(1) one 0.748, against 0.95 (A-008).

The options: ARMA(1,1), the widest; AR(1); or least squares on annual means. See the scan first.

![The change of rate against the break year, 2005 to 2014, for GCAG and GISTEMP, with the AR(1) band (darker) and the ARMA(1,1) band (lighter), which holds zero at every break; the scientist's 0.05 dashed.](walkthrough/break-scan.png)

*Move the break later and the change grows while its band widens.*

**Scientist (played):** Trust the ARMA(1,1) one. It is what Foster and Rahmstorf used, the residuals carry memory for months, and your runs show the AR(1) interval is too narrow. Keep the other two beside it, and say that even ARMA(1,1) covers less than it claims on nine years.

**Claude:** Recorded. The second call, the line form: one continuous line bending at 2010 gives a change of 0.131 C per decade for GISTEMP; two separate lines, free to jump at 2010, give 0.336. Zero is inside both under ARMA(1,1).

**Scientist (played):** The continuous line at 2010. Nothing physical jumps in 2010, and two free lines let a seven-year segment tilt itself on the last warm years. Show the two-line numbers beside it.

**Claude:** The third, where the periods meet: for GISTEMP the change of rate runs from 0.020 at a break in 2005 to 0.792 at 2014.

**Scientist (played):** From 1970 with the break at 2010, as I asked it. Picking a later break after seeing the scan is exactly the bias Beaulieu and colleagues warn about. Keep the scan in the result so a reader sees how much it moves.

## The preliminary result

**Claude:** The preliminary result opens with one screen. In part:

> **The estimate.** 0.131 C per decade (change of the GISTEMP warming rate at 2010, from 1970, ARMA(1,1) interval) (95 percent interval -0.167 to 0.428), from A-003.
>
> **What could change the conclusion.**
> - Whether the speed-up is real or matters: a rate from the 108 held-out months has a standard deviation of 0.146 C per decade, about three times the 0.05 you named, so a test there will likely be unable to decide.


To see everything that was tried, run `uv run tools/explore.py trail` at a terminal. It prints a table from the log, in order (a row `told` is your answer, with the question it answered):

```
What was tried in EXPLORATION-1, from its log: 9 analyses, 4 figure(s), 3 choice(s), 3 judgement call(s) put to you, 2 early answer(s), 1 note(s) and 3 dead end(s).
    #  what      which                       in plain words
    1  told      -                           asked: What difference in the warming rate would matter to you, ...
    3  dead end  -                           an analysis refused at the hold-out guard: `analyses/shape.py` holds a date past the cut-off ...
   24  told      CALL-001                    told the agent by throwaway-placeholder: "Trust the ARMA(1,1) one. ..."
```

A dead end is an analysis refused or failed. The other two were my slips: an analysis run without the helper file it imports, and a wrong path for that file.

## The review of the preliminary result

**Claude (after the review):** Every number matched its output record, and nothing changes the conclusion. Minor points do not send the preliminary result back; they would enter only a revised version, so I list them for you:

- the residuals' own memory gives a somewhat narrower interval than ARMA(1,1), zero still inside;
- the synthetic noise may overstate the 0.146 a little;
- from 1980 the AR(1) interval for GCAG just excludes zero;
- the cautions your request names (Hansen and Kharecha; Hausfather, Mann, Caldeira and others) were not read, and nobody read them before the plan;
- the count of refusals at the hold-out guard includes my wrong path.

## Is it worth testing?

**Claude:** That decision is yours. Zero is inside under every noise model and both line forms, and a test on nine later years is likely unable to decide. The four answers: *worth testing* (on the later GISTEMP months); *try something else first* (the adjusted question, which this machine cannot fetch); *not worth testing* (stop here); *needs an expert*. Please see the figures first.

**Scientist (played; the first sentence is the real scientist's):** Worth confirming in spirit, because whether warming has sped up is a live question with real consequences, and an independent test with its rules fixed before any new data is what the published claims don't have. Test it on the GISTEMP months the later releases add, knowing it will most likely come out unable to decide; I would rather know that than not test it.

**Claude:** Recorded in your words; it uses up none of the held-out data. The preliminary result goes to a confirmatory study, STUDY-1, which tests one claim, stated in advance, once.

## The plan, the simulation study, and a refusal

**Claude:** The plan: a straight line on the 108 new GISTEMP months alone, minus the working release's 1970 to 2009 rate, both widened by your ARMA(1,1); a speed-up claimed if the whole 95 percent interval lies above 0.05, ruled out if wholly below.

That is not the line bending at 2010 you chose, and the choice is mine, from the preliminary result's proposed plan; you were not asked. The new months come from another release and version of GISTEMP, so one line cannot run across both, and "compare rates, never levels" leaves two rates; it also drops the working release's 2010 to 2016, on which the preliminary result rested. You approve it only by registering the plan.

A dry run of the fetch reproduced the working release's file and estimate. The simulation study ran 1000 synthetic records per case, a warm end like a strong El Nino among them, with its seed drawn by the tool and its criteria fixed before it ran. Then I asked for the request to register the plan:

> REFUSED: rule excess-rate: the simulation study shows that this rule cannot decide on this data: false-positive rate 0.14 (needs at most 0.05); power 0.01 (needs 0.80); interval coverage 0.86 (needs 0.90). The criteria were fixed before the simulation ran, and they are not moved to what it measured. Three ways on: register an estimate instead [...]; wait for more data [...]; or stop [...]. Nothing was written

Plainly: with nine years the rule would almost never rule out a speed-up that is not there (the factory asks for 80 times in 100); it would claim one 14 times in 100 when the truth is exactly 0.05 (5 allowed); and its interval would cover the truth only 86 times in 100. Moving the bar is not one of the three ways on.

**Scientist (played):** Register an estimate. Waiting still leaves the spread well above 0.05, and the adjusted question needs series this machine cannot fetch. An estimate fixed in advance, read beside 0.05, is honest about how little nine years can say.

**Claude:** Done. Its one criterion is interval coverage at least 0.90, the usual value. It passes on 0.917, the lowest case without a warm end; with a warm end, a hard case, coverage is 0.858, reported beside the criterion and not held to it. My simulation script counted the warm-end cases against the rule (hence its 0.86) but not against the estimate; you did not choose that, the tool did not flag it, and the request shows both numbers.

![Left: how often the 95 percent interval covers the excess put in, case by case, against the criterion of 0.90; each label is the excess put in, in C per decade ("the edge" is 0.05, the difference that matters), and the two warm-end cases fall short. Right: the estimates of 1000 synthetic records with no speed-up, with 0.05 marked.](walkthrough/simulation-study.png)

*Right: with no speed-up at all, the estimate lands anywhere from about -0.4 to 0.5. Your 0.05 sits in the middle.*

Is the held-out data I proposed fair to the question?

**Scientist (played):** Fair for GISTEMP, by rate and not level; GCAG is rightly left out now that the package's GCAG is HadCRUT5. The version change from 3 to 4 is a real caveat, so put it first. I know roughly how warm those years were, and so does the model, so this tests the procedure more than the world.

## Registering the plan

**Claude:** The request to register the plan is ready (`studies/STUDY-1/registration-request/EVIDENCE.md`). Its top:

> **What you are deciding.** Whether to register the plan of STUDY-1, an estimate of the excess rate of the held-out GISTEMP months over the 1970 to 2009 rate. Registered, its held-out data is unblinded once: an estimate registered in advance, no verdict.

Below it are my recommendation (approve), your answers in your words, and the figures. If you agree, run this in a terminal of your own, not in my session:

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

**Claude:** I committed the study and your approval, then ran `sf.py unblind`; it needs no further approval, because registering the plan approved it. It ran once: it fetched the release of 2026-11-01 at a fixed version and kept the 108 GISTEMP months 2017-01 to 2025-12.

> Unblinded: the held-out data (test `held-out`) was unblinded once (unblinding 1). The estimate registered in advance: excess-rate 0.26 (95 percent interval -0.13 to 0.64). [...]

Plainly: the nine later years warm at about 0.44 C per decade against 0.18 for 1970 to 2009.

## The finding, and the result page

**Claude:** I wrote the finding from the output records only. Its headline:

> The excess rate of the 108 GISTEMP months that later releases add after the release of 2017-01-21, over the 1970 to 2009 rate of that release, is 0.26 C per decade (95 percent interval -0.13 to 0.64). This is an estimate registered in advance: the plan fixed what would be estimated, how, and how it would be reported before the held-out data was unblinded, and it gives no verdict.

Then the result page, `studies/STUDY-1/RESULT.md`. The tool fills its numbers and standing from the record, the estimate first; I wrote only the plain words, in the 250 words your settings allow:

> A demonstration of the factory, not a real study. Nine more years of GISTEMP warmed faster than the earlier decades, but the interval holds a slowdown, no change, the 0.05 that would matter and a speed-up several times larger: nine years cannot tell them apart.
>
> **What could change the conclusion.**
> - The two warm years at the end of the window are inside it: in the simulation study a warm end like theirs raised the estimate by about 0.12 C per decade with no speed-up put in.
> - The earlier and later rates come from two versions of GISTEMP, so a change of version may be part of the excess.
> - El Nino, volcanic and solar variation is treated as noise: the adjusted question is not asked.
>
> **What would settle it** *(your section)*. The adjusted question with El Nino, volcanic and solar series, or many more years; and the earlier rate in the newer version.

The reviewer read the finding and the page together and approved, with four minor points: a sentence on the interval's width that no output record supports; the refused rule's rates, which the finding does not give; the real interval wider than the simulated ones; and the page's missing figure. A minor point goes into a finding only with a new version and review. Attach a revised one, or sign this one with the four beside it?

**Scientist (played):** Sign this one with the four beside it. None changes what nine years can say, and the missing figure is for whoever maintains the factory.

## The sign-off

**Claude:** The request to sign off is ready (`studies/STUDY-1/sign-off-request/EVIDENCE.md`). It begins with the result page above, then asks whether to sign off the finding of STUDY-1:

> **What the agent recommends, and why.** **Sign off** (the agent's view, not the decision). [...]

Signing off means a true record of an estimate fixed in advance and what it gave, not a claim about warming. If you agree:

```
uv run tools/sf.py sign-off
```

*The scientist types it outside the sandbox. It shows the result page first, then asks:*

> Sign off? [y/N] **y** *(played)*
> Recorded on this machine (standing: approved on this machine). [...]
> result page refreshed with the standing of the sign-off: RESULT.md
> Signed off on this machine: the finding finding/015-finding.md.

(The 015 is the number of events in the study's log when the finding was attached, not a count of findings.) The page now says "Signed off", and the finding's first line says nobody else has verified the approvals made on this machine.

## On request: a notebook

**Scientist (played):** I'd like to see how much the last years carry.

**Claude:** `sf.py notebook` built a marimo notebook in `notebooks/STUDY-1/`, outside the study. Its first cell, "Reproduce the registered result", runs the registered analysis in a copy of the study and stops if the number differs, so you can trust what follows; here it gave the registered number. Below, a section headed "Not registered" is yours. Your variation, the later months ending at each year from 2019 to 2025, as `marimo run` shows it:

![The notebook as the scientist sees it: under "Reproduce the registered result", one sentence saying the registered number came back; the section headed Not registered; the reproduced output record as a table; and the scientist's variation, with the two straight lines the excess compares and the excess for each year the window could end, -0.22 if it ended in 2022.](walkthrough/notebook-variation.png)

Not registered and changing nothing: it puts the first caveat in numbers (the estimate turns on 2023 to 2025).

## On request: the paper

*From here an agent stood in for the scientist, in its own words and under the placeholder name, and the paper says so.*

**Scientist (played by an agent):** Now the paper.

**Claude:** I hand it to the writer, the agent that drafts the paper from the record after your sign-off and never touches the finding. A letter cites its data, the results for and against, the sources of its method and an assessment, and the study's library held none of these. The writer searched for them and proposes thirty-two (eight data citations, fourteen prior results, four sources of the method, two assessments, four on testing on later data), each with the address read, how much of it was read and its passages. One:

> - samset-2023: Samset et al. (2023), Steady global surface warming from 1973 to 2022 but increased warming rate after 1990, a prior result; [...] Read in full, at https://www.nature.com/articles/s43247-023-01061-4.pdf; it says [...] ("abstract, the step-up"): "However, we also find clear indications, in all observational series, of a step-up in warming rate since around 1990."; [...]

How they were read matters. Each page went to a small model that answers one question about it at a time, so "in full" means the whole text was open to that reader and was questioned, not that every sentence was seen. Nineteen works were read that way, six as an abstract, five as a short excerpt, two on the dataset's own page. (The DOI service was out of reach: the works' details were typed in as read, and their retraction is unchecked.)

**Scientist (played by an agent):** Yes, add all thirty-two. In this demonstration I stand in for the scientist and have read none of them beyond the passages listed here [...] and the paper must say so.

**Claude:** Recorded, as your word told to me. The writer then placed all thirty-two: where each goes in the paper and what it concludes, both halves where a work finds two things.

**Scientist (played by an agent):** Yes, all thirty-two as placed, with what each concludes and its passages. Hold the text to three things: Foster and Rahmstorf's two rates are of the adjusted NASA series at the end of 2024, as we read their Table 1; Samset's two findings are cited together; Goessling leaves the cause of the cloud decline open. [...]

**Claude:** The writer planned four figures, each around one sentence: the result, in its three periods; where it sits beside the published rates; when we will know; what the last three years do. A figure that sets your value beside a published one must draw each with its interval and say what the published one measures, and no output record held an interval for either trend. The analyst ran that and two more analyses as notebook variations; `sf.py` reran their code before drawing, and the paper's Methods says they were not part of the plan.

**Scientist (played by an agent):** Yes to all four. In the second, lead with the estimate, draw the published rates at two standard errors so that every interval is of one kind, and mark the forecast as a lower bound. [...]

**Claude:** `sf.py` drew each from its records alone, and the PDF sets each right after the Results paragraph that leads with its finding. The second, on its page:

![The top of page 6 of the draft: the end of the Results paragraph on Figure 2, which says the later trend cannot be told apart from any published rate and that the quantities are unlike; the figure, (a) the speed-up of 0.26 with its nominal 95 percent interval from -0.13 to 0.64 beside no change and 0.05, (b) the two trends and two published rates, each with an interval of about 95 percent, and a forecast drawn as a lower bound; and its caption.](walkthrough/paper-figure.png)

As your settings ask, the writer wrote an AGU letter on whether a trend has changed, from the fact sheet (numbers, figures and your decisions, drawn from the record). On the way `sf.py` refused, among others, three sentences that repeated six words of a work's passage and a date beside a citation whose passage does not give it. The Introduction and the Discussion are yours: the draft marks each in one line, and `notes-for-the-authors.md` beside it holds the evidence for them.

*The scientist writes the Introduction and the Discussion in `draft.md` and commits with `git commit -m "my edits"`. Here the agent standing in wrote them.*

**Claude:** Git says who edited what and when. The writer checked each of the forty-one sentences that credit a work against the passages it relies on, yours included, and `sf.py paper-draft --check` passed. The Use of AI statement is written from the record; the stand-in then replaced the sentence on who wrote the Introduction and ended it in its own words:

> [...] The review agent (claude-opus-5-5) reviewed the analysis; that review was not made in a fresh context and was not independent, as the review itself says. [...] The writer agent (claude-fable-5-2, then claude-opus-5-5, as it declared from one round to the next) drafted the text the authors did not write. [...] An AI agent that took the scientist's place in this demonstration wrote the Introduction and the Discussion and revised them after the referees' reports; the draft's history records them under a placeholder name. [...] of the works cited, the agents read 19 in full, 6 as an abstract, 5 as a short excerpt only and 2 on the dataset's own page, as declared when each work was added. [...] No person has read this draft.

![Page 4 of the draft: the second half of the Methods paragraph on where the study came from (the two-line value the exploration set beside its estimate, the continuous line you chose and why, the plan's change to two separate lines and what the record does and does not say about it), the paragraphs on the simulation study and on the analyses outside the plan with their dates, and the start of Results.](walkthrough/paper-page.png)

An earlier draft went to a referee, an agent in a fresh context that had done none of the work. Its verdict was major revision: the figure beside the literature compared unlike rates and drew no uncertainty, the citations rested on fragments of abstracts, and three statements about the study's process said more than its record. The works were then read past their abstracts and the paper written again from the start. A second referee, again an agent in a fresh context, found minor revision; the process statements, the interval's name and Figure 2's intervals were put right. A third referee, using the factory's new skill `referee-a-paper-draft` (each cited work looked up at its source, the numbers recomputed with its own code, every statement about the process checked against the logs), found major revision on the method's history: the draft said a two-line speed-up of 0.34 had prompted the study, where the exploration's estimate was 0.131 from one continuous line, which you chose over two free lines, and the plan then used two separate lines without the paper saying so or why. The writer answered it with the skill `answer-the-referee`: Methods now tells the exploration and the change of line form as the record holds them (no reason recorded beyond the plan's own, no question put to you, the plan approved as a whole), three analyses outside the plan give the interval under a likelihood fit of the noise (-0.07 to 0.58), the warm end like for like and the version 4 baseline with the plan's factor, and `response-to-referee.md` beside the draft answers each finding, the table first. What you see is that fourth draft, which no referee has read: `paper-drafts/STUDY-1/draft.pdf`. Still yours: reading the works themselves, the authors, an archive for the plan and the code, and the next referee. Nobody approves or signs the draft; it stays outside the record.

## Curating, and the close

**Claude:** The curating agent turned the note on the missing wiki page into a draft, "Releases of the datasets/global-temp record change the products behind them"; `waiting.py` lists it as waiting on you to accept or not. I closed the study:

> STUDY-1: closed, as finding signed.
> The registration of the plan: approved by you, on this machine (local).
> The sign-off: approved by you, on this machine (local).
> [...]
> Open notes: none.

Next, if you want: post the checksums `register` and `sign-off` printed somewhere that keeps dates, so your approvals' dates can be shown; measure the version change as a new study; and for a test that could decide, the adjusted question with series you supply, then months not yet published.

For each word and what a paper says, see [the words](WORDS.md).
