# Review of all tests (1–6) and what goes into the paper

Six tests were run. All run counts below are verified runs; "one block" means one cooldown
followed by back-to-back runs, so comparisons between blocks are descriptive
(docs/methodology-replication.md).

## The tests, one line each

| # | Question | Design | Key result |
|---|---|---|---|
| 1 | Does placement and work split matter? | A/B/C, EP and CG class B, 30 isolated runs each, cooldown before every run, random order | B over A: **1.29×** EP (CI 1.28–1.30), **2.27×** CG (CI 2.22–2.29); p_holm < 1e-10, A12 = 1. C = B (cool phone, controller never acted) |
| 2 | What happens under sustained load? | A/B/C, EP, 40 back-to-back runs each (7–8 min) | B 9.48 s per run, A 12.11 s; no slowdown within 8 min; C's reactive move cost +20% from run 28. Start temperatures differed |
| 3 | Does B throttle in 20 min, and does C pay off? | B vs C, 120 runs each (~20 min), stricter cooldown | B flat at 9.50 s (skin 25 → 36.7 °C). C held the skin at 36 °C but last 10 runs +19.6%, total +6.8%. B and C started 4 °C apart |
| 4 | Does a predictive guard avoid C's mistake? | G38 / B / G36, 120 runs each, same day, cooldown to 27 °C | G38 never engaged and matched B (1,140.3 vs 1,140.4 s). G36 engaged at minute 9 (35.2 °C), never reached 36 °C, moved no thread mid-run |
| 5 | Does B ever throttle? | B only, 380 runs (~65 min) | Skin reached **38.0 °C at minute 25.4** and was then **held at 38.0–38.4 °C** by the phone's own clock control; prime clock (1-min mean) 2,694 → ~2,480 MHz; run time 9.51 → 9.65–9.68 s (+1.5–2%); thermal status 0 throughout |
| 6 | Does B's advantage survive the thermal cap? | A only, 300 runs (~64 min), same day as Test 5 | A flat at 12.12 s, skin levelled off at ~37.1 °C, **never trimmed** (prime ~2,760 MHz throughout). First 60 min: **B 350 runs, A 281 → B did 1.25× the work** (cool phone: 1.27×) |

Supporting work used by several tests: profiling (per-core weights; CG counters: IPC 0.58 on the
little cores vs 2.85 on the prime core, memory stalls 50% vs 15%), split checks (dynamic
beats weighted for EP), the platform checks (scheduler = Linux + Samsung EMS, no root, LIGHT
throttling level at 40 °C), and the offline guard replay.

## What each test improved on the one before

| Step | What changed | Why it mattered |
|---|---|---|
| 1 → 2 | From isolated runs to back-to-back runs | Test 1 measures the strategies on a cool phone only; heat accumulates in real use |
| 2 → 3 | 20 min instead of 8; stricter cooldown; HAL thermal section and post-run window | Test 2 stopped before anything thermal happened, and its blocks started at different temperatures. The stale "cached" thermal section had been fixed just before |
| 3 → 4 | Predictive guard instead of fixed threshold; same-day B reference; cooldown to 27 °C; offline replay before phone time | Test 3 showed the reactive rule paid 20% for nothing. The replay showed the steady state can't be predicted early (two time constants), so the guard forecasts 3 min ahead |
| 4 → 5 | One hour instead of 20 min | Tests 3 and 4 were still rising slowly at 20 min; whether B ever throttles was open |
| 5 → 6 | The matching hour for the default | Test 5 alone can't say whether B's advantage survives the cap |
| Throughout | Corrections found by the tests themselves | Cached thermal section (stale); OMP_PLACES=cores mis-pinning; "38 °C is Android's limit" (it is the NONE slot, LIGHT is 40 °C); "EAS" (Samsung EMS); runs within a block are not independent |

## Critical assessment: what is strong, what is weak

**Strongest evidence**
- Test 1 is the only inferential test, and it is solid: independent runs, random order,
  30 per case, large effects with tight CIs, and a mechanism explained by counters (in-order
  little cores stall on CG's memory accesses).
- Tests 5 and 6 together give the cleanest sustained result: same day, same program, an hour
  each, and a within-block finding that needs no between-block statistics (B is trimmed
  only after reaching ~38 °C, A never is). The work-per-hour comparison (350 vs 281 runs) is
  large next to any plausible block-to-block variation (Tests 3, 4 and 5 put B's cool-phase
  median at 9.50–9.51 s in three separate blocks).

**Weaker evidence**
- All sustained tests: one block per strategy (descriptive only), EP only, no room
  temperature measured.
- Test 6 started 1.8 °C warmer than Test 5 (27.0 vs 25.2 °C). This favours B slightly
  (more minutes before its trim), but the effect on hour totals is small: B's trim costs
  ~2% and starts at minute 25.
- C vs G36 compares blocks from different days and start temperatures (29.0 vs 27.0 °C).
- Thermal status is blind to the throttling that actually happens on this phone; Tests 2–4
  rely on clocks and run time for "no throttling", which they show directly.
- The vendor control is opaque: we see the clocks fall, not its rule or target. B's prime
  clock was still drifting down at minute 60, so one hour is not a steady state either.
- Test 2 is superseded: shorter, uneven starts, and its analysis used between-block
  statistics.

## The main findings (what the paper can claim)

1. **Placement and work split matter a lot, and more for memory-bound code.** B is 1.29×
   (EP) and 2.27× (CG) faster than Android's default on a cool phone. The in-order A520s
   are the bottleneck for CG (Test 1 + counters).
2. **The advantage survives sustained heat.** Over an hour, B did 1.25× the work of the
   default, against 1.27× on a cool phone. The phone's own clock control trims B by ~2%
   once the skin reaches ~38 °C and never trims A, whose skin levels off at ~37 °C
   (Tests 5, 6).
3. **Avoiding heat costs more than the heat does.** Giving up the prime core costs ~20% per
   run (Tests 2, 3, 4); the throttling it avoids costs ~2% (Test 5). A heat-aware rule
   with a fixed threshold pays the 20% for nothing (Test 3); a predictive guard at the
   vendor's ~38 °C hold pays nothing when the limit isn't reached (Test 4) but would, on
   this phone, still trade 20% for 2% if it did engage.
4. **The platform hides its throttling.** Android's status stays 0; the vendor's control
   acts below it. A scheduler must watch clocks and progress, not the thermal status.

## Recommendation: three experiments in depth

Group the six tests into three experiments in the paper; the others become supporting
evidence or one paragraph on how the study progressed.

| Paper experiment | Built from | Why it earns the space | Figures |
|---|---|---|---|
| **I. Placement on a cool phone** | Test 1 + profiling counters | The only inferential result; both programs; explains the mechanism (in-order cores, memory-bound CG) | Boxplots of EP and CG run time for A/B/C (Test 1 figure); small table of IPC and memory-stall % per core type |
| **II. One hour under heat** | Tests 5 and 6 | Answers the question every reader will ask: does the speedup survive heat? Same-day pair, clean within-block finding, corrects the "38 °C" and "status 0" assumptions | `results/long-ab-2026-12-08/fig_long_ab.png` (run time, skin, prime clock over the hour); table of 60-min totals and per-window clocks (`long_compare.csv`) |
| **III. Heat-aware control: reactive vs predictive** | Test 3's C and Test 4 (G38, B, G36) | Delivers the third strategy honestly: what heat-awareness costs and when it's worth it; motivates the scheduler direction | Test 4's temperature figure (with the guard's engagement) and run-time figure; one-line comparison with Test 3's C |

**One paragraph each, no figures:** Test 2 (the pilot that showed the need for longer runs,
strict cooldowns and the correct thermal section); Test 3's B block (an independent
replication of B's flat first 20 minutes); the offline guard replay (why the guard
forecasts 3 min, not the steady state).

**Not worth space:** the smoke and split-check runs (methods detail; cite them in a sentence).

## Page budget (8 pages of content)

| Section | Pages |
|---|---|
| Introduction (question, three strategies, contributions as principles) | 0.75 |
| Background + related work (cores, Android layers, thermal model; the architecture figure) | 1.25 |
| Method (platform, NPB, runner with the loop figure, strategies, statistics incl. block = unit) | 1.25 |
| Experiment I: placement on a cool phone | 1.5 |
| Experiment II: one hour under heat | 1.25 |
| Experiment III: heat-aware control | 1.25 |
| Discussion: principles, limitations, scheduler direction, conclusion | 0.75 |

Two diagrams (architecture, loop) plus three result figures and two small tables fit this
budget at ACM column width. If space runs short, drop the loop figure (the layer figure
answers the research question) and shorten Background.
