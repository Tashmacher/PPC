# Placing parallel work on a heterogeneous phone CPU (PPC, FCUL)

A study of how **thread placement** and **work splitting** affect the performance and the heat of
parallel OpenMP programs on a phone CPU whose cores are not all alike. The phone is a Samsung
Galaxy A57 (Exynos `s5e8865`) with three clusters:

| Cluster | CPUs | Core | Max clock | Kernel `cpu_capacity` |
|---|---|---|---|---|
| Little | 0–2 | Cortex-A520 (in-order) | 1.95 GHz | 358 |
| Mid | 3–6 | Cortex-A720 (out-of-order) | 2.60 GHz | 914 |
| Prime | 7 | Cortex-A720 (out-of-order) | 2.91 GHz | 1024 |

The programs are two NAS Parallel Benchmarks at opposite extremes, from the C++ port NPB-CPP:
**EP** (compute-bound, no synchronisation) and **CG** (memory-bound, many barriers). Everything is
driven from a laptop over USB with `adb`, **without root**: the study can only change what an app
developer can change (affinity, thread count, the OpenMP schedule), and observes the rest.

## Research question

*How much does thread placement matter for parallel workloads on a heterogeneous mobile CPU, and
does a heat-aware placement policy pay off under sustained load?*

- **RQ1.** How much faster can user-level placement make a parallel program on this CPU, and why?
- **RQ2.** Does that advantage survive sustained heat, and does a placement that avoids heat cost
  less than the throttling it avoids?

The aim is not to search for an optimal schedule, but to compare placement **principles** that
follow from the hardware.

## Main results

| Finding | Evidence |
|---|---|
| Placement matters, most for memory-bound code: against Android's default, EP is **1.29×** faster on all 8 cores with a dynamic split, CG **2.27×** faster on the 4 mid cores only | Test 1 (30 independent runs per case, 95% CIs) |
| The in-order little cores stall on CG's irregular memory accesses (IPC 0.58 vs 2.85, half the cycles stalled on memory), which a single capacity number per core does not capture | profile + hardware counters |
| The advantage survives heat: over one hour, the performance placement did **1.25×** the work of the default (1.27× when cool) | Tests 5 and 6 |
| The phone's own clock control holds the skin near **38 °C** by trimming the prime core (about **2%** slower), while Android's thermal status stays at 0 (its first throttling level is 40 °C) | Test 5 |
| Avoiding heat by giving up the prime core costs about **20%** per run, roughly ten times the throttling it avoids; the predictive guard behaves better than the reactive controller but cannot change that trade-off | Tests 2, 3, 4 |

Rule of thumb: **place for performance first; give up capacity for heat only when the throttling it
avoids costs more than the capacity.** On this phone it does not. The sustained results come from
one block per strategy, so they are descriptive (see `docs/methodology-replication.md`).

## The conceptual idea (draw.io diagrams)

Two diagrams explain the set-up. Open them with [diagrams.net](https://app.diagrams.net) or the
Draw.io extension for VS Code.

### 1. The experiment loop: `docs/PPC.drawio` (PDF: `docs/PPC.pdf`)

A closed loop between the laptop and the phone. The laptop decides *how* a run is placed and
split; the phone runs it; the measurements come back and decide what is analysed next.

```mermaid
flowchart LR
    subgraph Laptop["Computer (laptop)"]
        NDK["Android NDK<br/>compiles the benchmarks"]
        R["Harness:<br/>Python runner"]
        AN["Python analysis"]
        ADB["adb client"]
    end
    subgraph Phone["Phone: Galaxy A57"]
        SH["adb shell + taskset<br/>+ OpenMP env"]
        NPB["NPB benchmark<br/>(EP / CG)"]
        SCH["Kernel scheduler<br/>(Linux + Samsung EMS)"]
        subgraph CPU
            P["Prime 2.91 GHz A720"]
            M["Mid 2.6 GHz A720 ×4"]
            L["Little 1.95 GHz A520 ×3"]
        end
    end
    NDK -- "binaries (once)" --> SH
    R --> ADB
    ADB -- "USB: run + settings" --> SH
    SH --> NPB --> SCH --> CPU
    SH -. "USB: run time, temperatures,<br/>clocks, counters" .-> R
    R --> AN
```

- **Forward path (run + settings):** for each run the runner chooses the CPUs the process may use
  (a `taskset` mask), the number of threads, whether they are pinned, and how the loop work is
  split (`OMP_SCHEDULE`, or a weighted split in the modified benchmark).
- **Return path (dashed):** NPB's own run time, the skin and SoC temperatures from Android's
  thermal service, the clock of each cluster, and optionally hardware counters (`simpleperf`).
- **Inside the phone,** threads that are not pinned are placed by the Linux scheduler together with
  Samsung's EMS module; the study can constrain that choice but not change the scheduler.

### 2. Where the study acts: `docs/phone-architecture.drawio` (PDF: `docs/phone-architecture.pdf`)

The phone drawn as four layers, marking where the study can **set** something and where it can
only **read**:

| Layer | What is there | Our role |
|---|---|---|
| 1. Application | NPB process (EP/CG), OpenMP runtime linked in | **We set** `OMP_NUM_THREADS` (how many threads) and `OMP_SCHEDULE` / `NPB_WEIGHTS` (how the work is split) |
| 2. Android user space | `taskset`, thermal service, `simpleperf`, cpusets, the `adb` shell (root cpuset, all CPUs allowed) | **We set** the CPU mask with `taskset`, and run the thermal control (reactive controller or predictive guard). **We read** temperatures and battery state |
| 3. Linux kernel | scheduler (Linux + Samsung EMS, uses `cpu_capacity`), `energy_aware` cpufreq governor (one policy per cluster), cgroups, perf events | **Read only**: the kernel decides placement and clocks; changing it needs root, which is not used |
| 4. Hardware | three clusters, private L1 (and L2), shared L3, PMU, thermal sensors | **Read only**: clocks, counters, sensors |

The point of the diagram: every lever in this study lives in the top two layers, which is exactly
what an ordinary app developer has. Which facts were measured on the phone and which come from
Arm's documentation is listed in `docs/figure-evidence.md`.

## Strategies

| | Strategy | What it does |
|---|---|---|
| **A** | Default | Unmodified NPB, 8 threads, no affinity: Android decides |
| **B** | Performance | EP: all 8 cores, one pinned thread each, `OMP_SCHEDULE=dynamic,1`. CG: the 4 mid cores, pinned, equal split |
| **C** | Reactive heat control | B, plus the runner moves all threads off the prime core (mask `7f`) when the skin reaches 36 °C, and back at 34 °C |
| **G** | Predictive guard | B, plus a guard that decides *before each run* whether to start it without the prime core, by projecting the skin temperature 3 minutes ahead (`runner/guard.py`). Never moves threads mid-run. Used with limits of 38 °C (G38) and 36 °C (G36) |

## Experiments

| Test | Question | Plan | Results | Analysis | Paper |
|---|---|---|---|---|---|
| Profile | Where does each program want to run? | `profile.json`, `split-check*.json` | `results/profile-2026-12-05`, `split-check-*` | `analyze.py` | §5 |
| 1 | A vs B vs C, isolated runs on a cool phone | `test1-isolated.json` | `results/test1-isolated-2026-12-07` | `analyze.py` | Exp I |
| 2 | Same, 40 back-to-back runs | `test2-sustained.json` | `results/test2-sustained-2026-12-07` | `sustained.py` | Exp II, III |
| 3 | B vs C for 20 minutes | `test3-long.json` | `results/test3-long-2026-12-07` | `sustained.py` | Exp III |
| 4 | Predictive guard: G38, B, G36 | `test4-guard.json` | `results/test4-guard-2026-12-08` | `sustained.py`, `guard_replay.py` | Exp III |
| 5 | B for one hour | `test5-long-b.json` | `results/test5-long-b-2026-12-08` | `sustained.py` | Exp II |
| 6 | A for one hour | `test6-long-a.json` | `results/test6-long-a-2026-12-08` | `sustained.py` | Exp II |
| – | Hour comparison B vs A | – | `results/long-ab-2026-12-08` | `long_compare.py` | Exp II figure |
| – | Reactive vs predictive | – | `results/heat-control-2026-12-08` | `heat_control_compare.py` | Exp III figure |

Each results folder has `raw.csv` (one row per run), `samples.csv` (clocks and temperatures every
0.5–1 s), `env.json` (phone build, kernel, governors, capacities, NDK, NPB commit, SHA-256 of every
binary, the plan) and, where written, `NOTES.md`.

## How to run the experiment

### 1. What you need

- **The phone** with *Developer options* and *USB debugging* enabled, connected by USB. No root is
  needed. Close all apps; the runner records the screen state but does not control it.
- **Android SDK platform-tools** (`adb`), and **Android NDK r30** to build the benchmarks.
- **Python 3** with `numpy`, `pandas`, `scipy` and `matplotlib`:
  ```
  pip install numpy pandas scipy matplotlib
  ```
- This repository with its submodule (the unmodified NPB-CPP):
  ```
  git submodule update --init
  ```

### 2. Point the scripts at your tools

Two paths are set as constants at the top of the scripts; edit them for your machine:

- `build/build.py`: `NDK = Path(r"...\android-ndk-r30")` (the compiler path below it assumes a
  Windows NDK; on Linux or macOS change `windows-x86_64` and drop the `.cmd`).
- `runner/run.py`: `ADB = r"...\platform-tools\adb.exe"`.

Check that the phone is visible:

```
adb devices          # the phone must be listed as "device", not "unauthorized"
```

### 3. Build and push the benchmarks

Both the unmodified binaries (strategy A, the baseline) and the modified ones (`.mod`, with a work
split chosen at run time, see `src-modified/CHANGES.md`) are needed:

```
python build/build.py ep cg --classes A B
python build/build.py ep cg --classes A B --src src-modified --suffix .mod
adb push build/bin /data/local/tmp/npb/
```

This gives `build/bin/ep.A`, `ep.A.mod`, `cg.B`, `cg.B.mod`, … on the laptop and
`/data/local/tmp/npb/bin/` on the phone. If the phone reports *Permission denied* when a binary is
started, run `adb shell chmod 755 /data/local/tmp/npb/bin/*`.

### 4. Check a plan before running it

A plan file in `runner/plans/` lists the configurations, the number of repetitions, the random
seed and the cooldown rules (all keys are explained in `runner/README.md`). A dry run prints the
order and the exact phone commands without running anything:

```
python runner/run.py runner/plans/smoke.json --out results/x --dry-run
python runner/run.py runner/plans/smoke.json --out results/smoke-<date>
```

`smoke.json` exercises every feature in about 3 minutes and is not data.

### 5. Run an experiment

```
python runner/run.py runner/plans/test1-isolated.json --out results/test1-isolated-<date>
```

The runner:

1. checks that the binaries on the phone have the same SHA-256 as `build/bin` (it refuses to start
   otherwise) and records the environment in `env.json`;
2. for each run, in the seeded random order, waits until the phone has cooled down to the plan's
   skin and SoC limits, starts the benchmark with its `taskset` mask and OpenMP settings, samples
   clocks and temperatures during the run, and applies the thermal controller or guard if the plan
   has one;
3. appends one row per run to `raw.csv` and the samples to `samples.csv`.

The output folder must not exist yet, so earlier data is never overwritten. Approximate durations
(as recorded): Test 1 about 40 min, Tests 2 and 3 about 1 h, Test 4 about 1.5–2 h, Tests 5 and 6
about 1 h each, plus the cooldown before each block.

**For comparable runs:** keep the phone on USB power with the screen off, in the same place, and do
not touch it during a block; run sustained plans (`"order": "sustained"`) from a cool phone. Room
temperature is not recorded by the runner, so note it yourself.

### 6. Analyse

```
python analysis/analyze.py   results/test1-isolated-2026-12-07     # isolated runs: medians, tests, box plots
python analysis/sustained.py results/test5-long-b-2026-12-08       # sustained blocks: trajectories, summaries
python analysis/guard_replay.py results/test3-long-2026-12-07      # replay the guard offline on recorded blocks
```

The two comparison figures used in the paper (run from `analysis/`):

```
cd analysis
python long_compare.py ../results/test5-long-b-2026-12-08 ../results/test6-long-a-2026-12-08 --out ../results/long-ab-2026-12-08
python heat_control_compare.py ../results/test3-long-2026-12-07 ../results/test4-guard-2026-12-08 --out ../results/heat-control-2026-12-08
```

Isolated runs (Test 1) are independent and get significance tests and confidence intervals.
Sustained blocks (Tests 2–6) are one block per strategy, so `sustained.py` labels its comparisons
as descriptive (`docs/methodology-replication.md`).

## Folder map

- `PLATFORM.md` – the phone and how each fact was measured (scheduler, governor, root, thermal thresholds)
- `LITERATURE.md` – literature notes
- `docs/PPC.drawio` – the experiment loop diagram (PDF: `docs/PPC.pdf`)
- `build/` – cross-compilation for Android (`build.py`, `config/`, `params/`); binaries in `build/bin`
- `src-modified/` – modified EP and CG with a run-time selectable work split (`CHANGES.md`)
- `runner/` – experiment runner (`run.py`), predictive guard (`guard.py`), plan files (`plans/`), `README.md`
- `analysis/` – analysis and figure scripts
- `results/` – raw data, figures and notes of every experiment
- `docs/` – architecture diagram, evidence for the figures, methodology notes, references, test review
- `vendor/NPB-CPP` – the unmodified NPB-CPP benchmarks (git submodule)

## Known limits

- One phone, two programs; sustained tests ran EP only, one block per strategy.
- Android's thermal readings refresh only every 8–10 s, so per-run temperature changes are only
  meaningful for runs of tens of seconds.
- `OMP_PLACES=cores` pins threads wrongly on this phone; the runner uses `OMP_PLACES=threads`
  (see `PLATFORM.md`).
- Energy is not measured (no power meter).

## Use of AI tools

Claude Code was used to build the build scripts, the experiment runner and the analysis scripts,
and to help draft the documentation. All measurements were run on the phone, and every number
comes from the recorded data.
