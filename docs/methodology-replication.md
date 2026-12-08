# Correction: the block is the unit of replication in the sustained tests

## The problem

In Tests 2–5 each strategy is one **block**: one cooldown, then 40–380 runs back-to-back.
The analysis treated every run in a block as an independent sample and gave Mann–Whitney
p-values, bootstrap confidence intervals and A12 between strategies (e.g. "A takes 1.28× as
long, 95 % CI 1.27–1.28" in Test 2; "G38 vs B: p = 0.93" in Test 4). That is
**pseudo-replication**, for three reasons:

1. **Runs within a block are not independent.** Each run starts at the temperature the
   previous one left, so its clocks and time depend on the runs before it (serial
   correlation). 120 runs from one block carry far less information than 120 independent
   runs.
2. **Block-level conditions are confounded with the strategy.** Everything that is fixed for
   a block applies to every run in it: start temperature (B 25.0 vs C 29.0 °C in Test 3),
   room temperature, battery state, the time of day and the order of the blocks. A
   difference between two blocks can come from any of these, and a within-block test cannot
   tell them apart from the strategy.
3. **One block per strategy means n = 1** at the level where the strategy was applied. With
   n = 1 there is no estimate of block-to-block variation, so no valid p-value or confidence
   interval *between strategies* can be computed from these data.

Test 1 does not have this problem. Every run there had its own cooldown, and all
(configuration, repetition) pairs ran in one seeded random order, so the runs are the
experimental units and the tests and confidence intervals there are valid. Their scope is
still this one phone.

## What changes

**Test 1:** no change. It remains the inferential evidence (speedups with CIs, Holm-corrected
p-values, A12).

**Tests 2–5:** reported **descriptively**, one block per strategy:
- per-block trajectories (run time, skin and SoC temperature, clocks over time), the figures
  that carry these tests;
- per-block summaries: median run time over phases (first 10 / last 10 runs), total compute
  time, runs per minute, start/max/end temperatures, thermal status, number of runs where the
  controller or guard acted;
- differences between blocks stated as observed differences ("B completed 120 runs in
  1 140 s, C in 1 222 s"), not as significant or not significant;
- start temperature and block order given next to every comparison;
- no p-values, CIs or A12 between sustained blocks.

The within-block statistics can stay in the CSVs as a description of each block (how stable
B's run time was inside its block, say), labelled as such.

Some sustained claims are **within one block** and need no comparison between blocks. They
are the strongest results of these tests:
- "B's run time did not change between its first and last 10 runs while the skin rose
  25 → 37 °C" (no throttling within the block);
- "the guard engaged at minute 9 and the skin never reached 36 °C afterwards";
- "no thread was moved mid-run".

**What would allow inference across sustained blocks:** k ≥ 3 blocks per strategy, in a
randomised or counterbalanced block order, each from the same cooldown target; then compare
block totals (n = k per strategy). At ~20 min per block plus a ~16 min cooldown that is
about 2 h per strategy. State this as a limitation and future work.

## Text for the paper

**Statistics subsection (add after the existing paragraph):**

> In Test~1 every run is preceded by a cooldown and all runs are executed in one random
> order, so runs are independent experimental units and the tests above apply. In the
> sustained tests (Tests~2--5) each strategy is a single block of back-to-back runs: each
> run starts from the temperature left by the previous one, and conditions that are fixed
> for a block (start temperature, room, battery, order) are confounded with the strategy.
> The unit of replication is therefore the block, and with one block per strategy no
> test or confidence interval between strategies is valid~\cite{hurlbert1984pseudo,kalibera2013rigorous}.
> We report the sustained tests descriptively: per-block trajectories and summaries, with
> each block's start temperature, and claims that hold within a single block.

**Test 2 results (replace the sentence with the CI and $A_{12}$):**

> B was the fastest throughout: 9.48\,s per run and 5.9 runs per minute, against
> 12.11\,s and 4.7 runs per minute for A, consistent with Test~1's isolated speedup
> (1.29$\times$).

**Test 4 (when written):** "G38 never engaged; its run times and total (1\,140.3\,s) are
the same as B's (1\,140.4\,s) within the 0.01\,s resolution of NPB's timer", not "p = 0.93".

**Limitations:** "Each sustained strategy was run as a single block, so differences between
sustained blocks are descriptive; replicated blocks in a counterbalanced order would be
needed to test them."

## References to add (verify before citing)

- S. H. Hurlbert, "Pseudoreplication and the design of ecological field experiments",
  *Ecological Monographs* 54(2), 1984. The classic definition of pseudo-replication.
- T. Kalibera and R. Jones, "Rigorous benchmarking in reasonable time", ISMM 2013.
  Repetition at several levels (executions vs iterations within an execution) and why
  iterations within one execution cannot stand in for independent executions; the closest
  computer-systems analogue to our runs within a block.
- Georges et al. (OOPSLA 2007), already cited, make the same distinction between repeated
  VM invocations and iterations within one invocation.
