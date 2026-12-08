# Test 4: predictive thermal guard (8 Dec 2026)

Plan: `runner/plans/test4-guard.json`. EP class B, 8 threads, `OMP_SCHEDULE=dynamic,1`, 120
back-to-back runs (~20 min) per block, block order G38 → B → G36 (seeded). Guard rule and
parameters: `runner/guard.py` (3-min forecast from the last 5 min, after 3 min of warm-up).
Parameters were fixed before the run and not changed afterwards. All 360 runs verified;
thermal status 0 (no throttling) throughout. Figures and `sustained_summary.csv` /
`tests.csv` from `analysis/sustained.py`.

| Block | Start skin | Max skin | Median run | Total compute | Runs without prime | Mid-run moves |
|---|---|---|---|---|---|---|
| G38 (guard, limit 38 °C) | 25.8 °C | 36.8 °C | 9.50 s | 1 140.3 s | 0 | 0 |
| B (all cores, no guard) | 27.0 °C | 37.1 °C | 9.50 s | 1 140.4 s | — | — |
| G36 (guard, limit 36 °C) | 27.0 °C | 35.2 °C | 11.37 s | 1 267.7 s | 67 (from run 54, minute 9.0) | 0 |

**G38 vs B: the guard costs nothing when the limit is not approached.** (Correction, 8 Dec:
38 °C is not Android's throttling level, which is 40 °C (LIGHT); it is about where the phone's
own frequency control starts trimming clocks, see Test 5 and PLATFORM.md. The plan's
"Android's real 38 C skin limit" is wrong; the result below is unaffected.) It never engaged
(last forecast 37.1 °C < 37.8 °C trigger), and run times are the same as B's
(median 9.50 s in both; totals 1 140.3 vs 1 140.4 s). This describes two blocks; it is
not a test: each strategy is one block, so `tests.csv` is descriptive only
(docs/methodology-replication.md).

**G36: the guard acts before the limit, not at it.** Before run 54 the skin was 35.2 °C and
the 3-min forecast reached 36.0 °C on two consecutive decisions, so from then on every run
started on CPUs 0–6. The skin never reached 36 °C (max 35.2 °C) and settled at
about 34.5 °C; no thread was moved mid-run. It did not give the prime core back, because
the skin never fell 2 °C below the limit (release at 34.0 °C).

**Compared with Test 3's reactive C (same 36 °C threshold), with caution:** C moved
threads mid-run in 54 runs, reached 36.1 °C and held about 36.0 °C, with a total of
1 221.8 s. G36 moved none, stayed 0.8 °C under the limit, and took 1 267.7 s (+3.8 %). It
paid for the larger margin by giving up the prime core in more runs (67 vs 54; C first moved threads in run 48). The
comparison crosses days and start temperatures (C started at 29.0 °C, G36 at 27.0 °C), so
it shows the difference in behaviour, not a controlled speed difference.

Side observation: with the prime core removed from the start of every run, the skin
settled about 1.5 °C lower (≈34.5 °C) than with the reactive controller (≈36.0 °C), which
also starts every run on all 8 cores (cross-day, indicative only).

B reached 37.1 °C here (Test 3: 36.7 °C, starting 2 °C cooler). Neither is a steady state:
Test 5 (B for 60 min) reached 38 °C at minute 25 and was then held there by the phone's own
frequency control.
