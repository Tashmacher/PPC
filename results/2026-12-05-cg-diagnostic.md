# CG diagnostic (5 Dec 2026) — exploratory, not part of the main data

Phone SM-A576B, NPB-CPP OpenMP commit 5bc1e2c, unmodified, built with NDK r30 (`build/build.py`).
Cooldown 15 s between configurations (20–60 s for the class B / EP runs).
Temperatures were read from the wrong (cached) section of `dumpsys thermalservice` and are
therefore not reported. Scripts: `cgdiag.sh`, `cgdiag2.sh` (session scratch, reproduced below in
`taskset` mask / env form).

## CG class A, 3 runs each (seconds)

| Configuration | taskset mask | Env | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|---|
| 1 thread, prime core | 80 | | 0.65 | 0.64 | 0.65 |
| 1 thread, mid core | 08 | | 0.82 | 0.82 | 0.82 |
| 1 thread, little core | 01 | | 4.95 | 5.06 | 5.01 |
| 8 threads, unpinned | ff | | 0.83 | 0.81 | 0.81 |
| 8 threads, one per core | ff | OMP_PROC_BIND=true OMP_PLACES=cores | 0.65 | 0.65 | 0.68 |
| 8 threads, no spin-wait | ff | KMP_BLOCKTIME=0 | 2.20 | 2.33 | 2.42 |
| 3 threads, little 0–2 | 07 | bound | 2.14 | 2.19 | 2.29 |
| 4 threads, mid 3–6 | 78 | bound | 0.41 | 0.42 | 0.42 |
| 5 threads, mid + prime 3–7 | f8 | bound | 0.41 | 0.41 | 0.41 |

## Single runs

| Program | Configuration | Time (s) |
|---|---|---|
| EP class A | 1 thread, prime (80) | 13.07 |
| EP class A | 1 thread, little (01) | 37.61 |
| CG class B | 4 threads, mid 3–6, bound | 28.92 |
| CG class B | 8 threads, one per core, bound | 78.53 |
| CG class B | 1 thread, unpinned (1 Dec) | 46.17 |
| CG class B | 8 threads, unpinned (1 Dec, after EP runs) | 85.10 |

## Derived

- Little vs prime, 1 thread: EP 2.9× slower (kernel `cpu_capacity` predicts 1024/358 = 2.86×);
  CG 7.7× slower.
- CG A, 8 threads with equal split: little core's 1/8 share = 5.0 / 8 ≈ 0.63 s; measured 0.65 s.
- CG A on 4 mid cores: 2.0× faster than 1 mid core (not 4×); adding the prime core: no change.

## Hardware counters, 1 thread, little (cpu 0, mask 01) vs prime (cpu 7, mask 80)

`OMP_NUM_THREADS=1 taskset <mask> simpleperf stat -e cpu-cycles:u,instructions:u,raw-stall-backend-mem:u,raw-stall-backend-membound:u,cache-misses:u ./<prog>`
(user-space only; kernel counting is not allowed from adb shell). One run each, 10 s apart.

| | CG A little | CG A prime | EP W little | EP W prime |
|---|---|---|---|---|
| Time (s, simpleperf total) | 7.29 | 0.96 | 4.74 | 1.65 |
| Cycles | 13.03 G | 2.67 G | 8.94 G | 4.70 G |
| Instructions | 7.605 G | 7.605 G | 3.540 G | 3.540 G |
| Avg clock (GHz) | 1.80 | 2.80 | 1.90 | 2.86 |
| IPC (instr / cycle) | 0.58 | 2.85 | 0.40 | 0.75 |
| Memory-stall cycles (`stall-backend-mem`) | 6.47 G (**50 %**) | 0.41 G (15 %) | 0.015 G (0.2 %) | 0.014 G (0.3 %) |
| `cache-misses` (generic event) | 795 M | 574 M | 18 M | 17 M |
| Memory-stall cycles per miss | 8.1 | 0.7 | — | — |

Time ratio little/prime = cycle ratio × clock ratio:
CG 4.9 × 1.56 ≈ 7.6; EP 1.9 × 1.51 ≈ 2.9.
Identical instruction counts on both cores confirm the same work was done.
