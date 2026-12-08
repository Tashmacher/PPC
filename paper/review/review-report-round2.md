# Elephant-Goldfish review, round 2 (main.tex at a68a91c)

**Method.** Eight new goldfish reviewers checked the paper against `template-requirements.md`. They did not see the round-1 report. Seven used the EGM structural reviewer (one per template section) and one used the comprehension reviewer (the whole paper, read as a newcomer). The elephant then checked each finding against the paper and the raw data.

## 1. Template compliance: round 1 against round 2

| Template part | Round 1 | Round 2 |
|---|---|---|
| Abstract (2–3 sentences) | Not met (9 sentences) | Met (3 sentences; dense, about 200 words) |
| Intro: Context, Problem, Motivation | Met | Met |
| Intro: Goals | Partly | Met (goals, RQ1/RQ2, 4 contributions) |
| Intro: Outline | Met | Met |
| Background | Partly | Mostly met (a few terms still unglossed) |
| Related Work | Partly | Met (limitations and an explicit gap) |
| Section 4 (method, results) | Met | Met |
| Forthcoming: work and objectives | Partly | Met |
| Chronological plan | Not met | Partly met (relative weeks, no dates) |
| Contributions, self-assessment, difficulties | Not met | Met |
| References | Not met | Met, except one printing note (finding 2) |

**No blockers remain.** Every reviewer reported zero blockers.

## 2. Findings, verified

Severity: **M** = major, **m** = minor. Line numbers refer to main.tex at a68a91c.

| # | Sev | Where | Finding | Elephant check | Suggested fix |
|---|---|---|---|---|---|
| 1 | M | Background l.179–180 | Says class W is used "for counter runs", but CG's counters are class A (Table 3); only EP's are W | **Confirmed. My error from round 1** | "W for EP's counter runs" |
| 2 | M | references.bib, krishna2018compiler | Note "…no proceedings version found" prints in the reference list | Confirmed | Replace with "arXiv preprint; presented at EEHCO, HiPEAC 2016" |
| 3 | M | Abstract l.40–41; Intro contribution (3) | "trims the prime core by about 2%": the clock trim is about 8% (2694→2479 MHz); about 2% is the run-time cost | Confirmed | "trims the prime core's clock, costing about 2% of run time" |
| 4 | M | Abstract l.44–46; Conclusions | The sustained claims generalise to "parallel work", but only EP was run sustained | Confirmed | Scope to EP: "for EP under an hour of load" |
| 5 | M | Exp III Discussion | The 20-minute blocks end before the trim (minute 25.4), so the avoided cost is taken from Exp II and never observed in Exp III | Confirmed (the text does cite Exp II, but doesn't say why) | Add one sentence saying so |
| 6 | M | Lessons l.728–730 vs Exp I | CG default 0.81–0.83 s (diagnostic) against 0.93 s (Exp I) is unreconciled | Confirmed: the diagnostic was an exploratory 3-run session with 15 s cooldowns and unknown temperatures | Say so; state that A uses the runtime defaults (spin-wait) |
| 7 | M | Method l.344–346 | Guard tuned on "earlier traces", not named, so there is a risk of tuning on test data | Valid concern; the paper says the parameters were fixed before session 2, so the test traces were not used for tuning, but it does not name the tuning traces | Name them and say they are disjoint |
| 8 | M | Profile l.379–383, l.447–453 | Profile protocol (cooldown, order) not stated; IPC 2.52→1.60 and stalls 7→53% not in any table | Confirmed | One protocol sentence; put the two numbers in Table 2 or the caption |
| 9 | M | Background | NPB itself, its self-verification and 0.01 s timer, "barrier", taskset masks and "memory-bound" are not defined | Confirmed | Two short glosses in Background |
| 10 | M | Related Work | Missing strands: Linux/Android heterogeneous scheduling (HMP, EAS) and phone thermal-throttling measurement studies | Plausible; would need new verified citations | Add 1–2 citations each, or state them as out of scope |
| 11 | m | Intro | Motivation comes after Goals (template order is Context, Problem, Motivation, Goals); no short opening overview | Confirmed | Move Motivation before Goals |
| 12 | m | Intro contribution (2) | "counter evidence" rests on one-run counters | Valid (the 5-run profile agrees) | "counter measurements consistent with…" |
| 13 | m | Intro l.108 | "We found no study" | Fine as worded; could soften | "To our knowledge, no study…" |
| 14 | m | Plan | Relative weeks, no dates or deliverables; week 5 has no success criterion | Confirmed | **Needs your dates** |
| 15 | m | Exp II l.535 | Short-block heating rate 1.23 °C/min against about 0.93 in the hour block | Valid: heating slows as the case warms | "the rate falls as the phone warms" |
| 16 | m | Stats l.362 | A12 direction and the Holm family size are not stated | Valid | State the direction and the number of comparisons in the Holm family |
| 17 | m | Fig. 1 | The heat controller may be drawn inside the phone layer, while the caption puts the runner on the laptop | Needs a visual check | Check the diagram |
| 18 | m | references.bib arm102547 | No year, so it prints "n.d." | Confirmed | Add an access year |
| 19 | m | Exp III | "the predictive guard is the better way" rests on C vs G36 from different sessions | Valid | Hedge: "appears the better way" |

## 3. Rejected after checking

- **"C's cost is +6.8%, not +6.9%."** From the raw data: 1221.79 / 1143.46 = 1.06850, which is +6.85%, rounded to +6.9%. The paper is right.
- **"40 runs take 6.3 min, not 7–9."** 7–9 minutes is wall-clock time including runner overhead (rejected in round 1 too).
- **"Abstract too long."** The template asks for 2–3 sentences, and it has 3. The density is a style matter.
