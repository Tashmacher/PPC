# Changes to NPB-CPP for the work-split study

Base: NPB-CPP, NPB-OMP, commit `5bc1e2c` (GMAP/PUCRS, MIT licence), in `vendor/NPB-CPP` (untouched).
Modified copies: `EP/ep.cpp`, `CG/cg.cpp`, plus the new helper `npb_split.hpp`.
Every changed line is marked `study change`. Reproduce the diff with
`diff --strip-trailing-cr ../vendor/NPB-CPP/NPB-OMP/CG/cg.cpp CG/cg.cpp` (same for EP).

Built with `python ../build/build.py ep cg --classes A B --src ../src-modified --suffix .mod`
→ `build/bin/ep.A.mod`, `cg.B.mod`, … The unmodified binaries stay the baseline (approach A).

## Why

Unmodified NPB splits every parallel loop into equal parts (OpenMP's default static schedule;
NPB has no `schedule` clause). On this phone a little core runs EP at 0.34× and CG at 0.13× the
speed of the prime core (phase-1 profile), so with an equal split every thread waits for the
little cores. The changes let the split be chosen at run time without recompiling.

## How the split is chosen (environment variables)

| Setting | Split |
|---|---|
| nothing | equal (static), as unmodified NPB |
| `OMP_SCHEDULE=dynamic,<chunk>` | dynamic: threads take chunks as they finish |
| `NPB_WEIGHTS=w0,…,w7` (EP only) | weighted: each thread gets a share proportional to the weight of its CPU; needs `OMP_PROC_BIND=true OMP_PLACES=threads` |
| `NPB_SPLIT_DEBUG=1` | prints each thread's CPU, weight and iteration range |

## EP (`ep.cpp`)

- Include path of `npb-CPP.hpp` (build reason only).
- The `sx, sy` reduction moved from `#pragma omp for` to `#pragma omp parallel`, so it covers both paths.
- The loop body (one batch of random numbers) is placed in a lambda `batch(k)`. Its scratch
  variables are declared inside the lambda, and it sums into local `lsx, lsy`, added to `sx, sy`
  at the end of each batch. (A first version captured them by reference: 16% slower than the
  original with the same equal split, 5.71 vs 4.92 s. After the fix: 1 thread 13.03 vs 13.04 s;
  8 threads equal split 5.12 vs 4.94 s, a residual 3.6% — results of 6 Dec, `results/split-check-ep2-2026-12-06`.)
- Weighted path: `npb_split_range()` gives the thread a contiguous range of batches; otherwise
  `#pragma omp for schedule(runtime)`.

## CG (`cg.cpp`), function `conj_grad` only

- `schedule(runtime)` added to its 8 `#pragma omp for` loops.
- The two sparse matrix-vector loops lose `nowait`. With `nowait`, the next loop reads `q[j]` /
  `r[j]` that the *same* thread wrote, which is only guaranteed when both loops use the same static
  partition. Under a dynamic split it is not, so the implicit barrier is required for correctness.
  This adds two barriers per CG iteration in every mode; its cost is measured by comparing
  `cg.*.mod` (no `OMP_SCHEDULE`) with unmodified `cg.*`.
- No weighted split for CG: every loop in `conj_grad` would need a hand-written reduction, and the
  profile already shows the best CG placement excludes the little cores (memory-bandwidth bound:
  4 mid cores = 5 mid+prime cores = 0.41 s).

## Correctness

NPB verifies its own result at the end of every run (`Verification = SUCCESSFUL`); the runner
records it and the analysis excludes any failed run. Sums in EP are added in a different order
under different splits; the verification tolerance (1e-8 relative) covers that.
