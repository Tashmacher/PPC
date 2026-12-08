# Evidence for the two infrastructure figures

Every label in the figures must be backed by a measurement on the phone (M), our own code
or files in this repository (R), or an external source to cite (C). External sources are
given by their key in `docs/references-infrastructure.bib` (checked on the live pages on
8 Dec 2026; to be merged into `paper/references.bib`).

## Where each figure goes

| Figure | Section | Role |
|---|---|---|
| `PPC.drawio`, the experiment loop | 4 Setup and Method, Runner subsection | How a run is set up, launched and measured, and what comes back. Shows the levers (taskset, OpenMP env) and the return path the guard uses |
| `docs/phone-architecture.drawio`, the layers | 2 Background, or 4.1 Platform | Where in the stack the study can act (layers 1–2) and where it can only observe (layers 3–4) |

With room for only one figure, keep the layer figure; it answers the research question
"where can placement be controlled?" directly.

## PPC.drawio, element by element

| Element | Claim | Evidence | Type |
|---|---|---|---|
| Computer | A laptop drives all experiments | `env.json` → `laptop` (OS, Python version) in every results folder | R |
| Harness Python runner | Our runner launches, samples and records every run | `runner/run.py`, `runner/README.md` | R |
| Python analysis | Statistics and figures are computed on the laptop from the raw CSVs | `analysis/analyze.py`, `analysis/sustained.py` | R |
| Android NDK, compiles benchmarks | Benchmarks are cross-compiled once on the laptop with NDK r30 (Clang 21.0, OpenMP linked statically) | `build/build.py` (flags); `env.json` → `ndk` (`Pkg.Revision = 30.0.16248370`); SHA-256 of every binary on laptop and phone match (`binaries_sha256_*`) | R, M |
| adb client, USB | The runner talks to the phone over USB through Android Debug Bridge | `run.py` (`ADB` path, `PhoneShell`); `adb` | R, C |
| run + settings | Each run is started with a CPU mask and OpenMP environment | `run.py` → `build_command()`; the exact command per run is stored in `raw.csv` (`mask`, `threads`, `bind`, `env`) | R |
| run time, temperatures, clocks, counters (return arrow) | Data comes back to the runner | Run time: NPB's own "Time in seconds" (`parse_npb`). Temperatures: `dumpsys thermalservice`, HAL section (`parse_thermal`; PLATFORM.md explains why not the cached section). Clocks: `/sys/devices/system/cpu/cpufreq/policy{0,3,7}/scaling_cur_freq`. Counters: `simpleperf stat` with `:u` events (`simpleperf`). Thermal status levels and skin temperature: `aosp_thermal`. All in `raw.csv` / `samples.csv` | R, M |
| adb shell + taskset | Runs start from an adb shell, pinned with toybox `taskset`; adb shell is in the root cpuset, so the mask is not narrowed by Android | PLATFORM.md (cpusets table; "root cpuset, affinity mask ff") | M |
| + OpenMP env | Thread count, binding and work split are set through `OMP_NUM_THREADS`, `OMP_PROC_BIND`/`OMP_PLACES`, `OMP_SCHEDULE`, `NPB_WEIGHTS` | `run.py` → `build_command()`; `src-modified/CHANGES.md`; `openmp61` (OpenMP 6.1, Nov 2026: §4.1.3, 4.1.6, 4.1.7, 4.3.1); `OMP_PLACES=cores` bug measured in PLATFORM.md | R, M, C |
| NPB benchmark | NPB-CPP OpenMP version, EP and CG, commit 5bc1e2c | `env.json` → `npb_commit`; Löff et al., FGCS 2021 (`loff2021npbcpp`); Bailey et al. 1991 (`bailey1991npb`) | R, C |
| Phone Galaxy A57 | Samsung Galaxy A57, SM-A576B, Android 17, kernel 6.12 | `env.json` → `phone_model`, `phone_fingerprint`, `kernel`; PLATFORM.md | M |
| Kernel scheduler (Linux + Samsung EMS module) | Threads we do not pin are placed by the Linux scheduler together with Samsung's vendor module `ems` | `ems` module loaded, with energy tables and per-cluster groups 0/3/7; governor `energy_aware`, not schedutil; Linux EAS built in but its state unreadable (`results/platform-checks-2026-12-08/scheduler-and-root.txt`, PLATFORM.md). Mainline EAS is unsupported with governors other than schedutil (`linux_eas`, §6.4), so the figure does not claim EAS. EMS is Samsung's own code; no public Samsung document was found to cite, so describe it only by what was observed | M, C |
| CPU: Prime 2.91 GHz Cortex-A720, 1 core | CPU 7 | `/proc/cpuinfo` CPU part `0xd81` = Cortex-A720; `cpuinfo_max_freq` of `policy7`; PLATFORM.md cores table | M |
| Mid 2.6 GHz Cortex-A720, 4 cores | CPUs 3–6 | Same, `policy3` | M |
| Little 1.95 GHz Cortex-A520, 3 cores | CPUs 0–2 | `/proc/cpuinfo` CPU part `0xd80` = Cortex-A520; `policy0` | M |
| (core names) | Mapping of part numbers to core names | MIDR_EL1 PartNum 0xD81 = Cortex-A720 (`arm102530`), 0xD80 = Cortex-A520 (`arm102517`) | C |

## phone-architecture.drawio, claims beyond PPC.drawio

| Claim | Evidence | Type |
|---|---|---|
| cpu_capacity 358 / 914 / 1024 | `env.json` → `cpu_capacity` | M |
| Governor `energy_aware`, one policy per cluster (0, 3, 7) | `env.json` → `governors`; PLATFORM.md | M |
| cpusets: top-app 0–7, foreground 0–6, background 0–2 | PLATFORM.md cpusets table. Android's documentation (`aosp_cgroups`) describes the task-profile mechanism but does **not** list these groups, so the values are our measurement only | M |
| Thermal service refreshes every ~8–10 s | PLATFORM.md (measured 6 Dec) | M |
| First throttling level (LIGHT) at skin 40 °C | Thresholds read from the HAL (`results/platform-checks-2026-12-08/thermal-thresholds.txt`), indexed by severity starting at NONE as defined in AOSP `TemperatureThreshold.aidl` / `ThrottlingSeverity.aidl`; 38 °C is the NONE slot (PLATFORM.md). Earlier versions of this figure said 38 °C | M, C |
| In-order A520 | `arm102517`, features page: "In-order pipeline" | C |
| Out-of-order A720 | **Not stated in those words** in `arm102530`; its technical overview lists register rename and an instruction-issue stage, the building blocks of out-of-order execution. Consistent with our counters (CG IPC 0.58 on the A520 vs 2.85 on the A720, `results/2026-12-05-cg-diagnostic.md`). Write "out-of-order (register renaming, [arm102530])" or find an Arm source that says it explicitly | C (indirect), M |
| L1 per core, shared L3 (DSU) | L1 per core (`arm102530`, `arm102517`); "All the cores and complexes in the DSU-120 DynamIQ cluster share the L3 cache" (`arm102547`). Sizes are configuration options, and sysfs cache info is unreliable on this kernel (PLATFORM.md), so no sizes are given | C |
| L2 marked * (layout not measured) | A720: "unified and private to each Cortex-A720 core" (`arm102530`). A520: optional L2 "private to a complex" of one or two cores, shared when the complex has two (`arm102517`). Which A520 option this SoC uses is not known | C |
| RAM 7.3 GB | PLATFORM.md (`MemTotal 7 609 632 kB`) | M |
| Changing governor or scheduler settings needs root (not used) | adb runs as uid 2000 (shell), no `su`; writing the governor's current value back is refused (*Permission denied*), as is the `sched_energy_aware` sysctl (PLATFORM.md, raw output in `results/platform-checks-2026-12-08/`) | M |
| Our controls: taskset, OMP_* / NPB_WEIGHTS, thermal control (reactive and predictive guard) | `runner/run.py`, `runner/guard.py`, `src-modified/` | R |

## Draft captions

Each caption separates what was **measured on this phone** from what comes from
**documentation**, so a reader knows which labels are evidence and which are background.

**PPC.drawio (Setup and Method):**

> **Figure X. Experiment loop.** A Python runner on the laptop starts each benchmark run on
> the phone over USB (Android Debug Bridge), choosing the CPUs it may use (`taskset` mask)
> and the OpenMP thread count, binding and work split. During and after the run it reads
> back NPB's own run time, the skin and SoC temperatures (Android thermal service), the clock
> of each cluster (cpufreq sysfs) and, optionally, hardware counters (simpleperf). Threads
> that are not pinned are placed by the kernel scheduler (Linux with Samsung's EMS module). Measured on this phone: model, core
> count and type per cluster (`/proc/cpuinfo`), maximum clocks (cpufreq) and the kernel
> scheduler's capacity values. Core names follow Arm's documentation [arm102530, arm102517].

**phone-architecture.drawio (Background):**

> **Figure Y. Where the study acts.** The four layers of the phone and the points where
> thread placement can be controlled without root: the application layer (OpenMP thread
> count, binding and work split, in our modified NPB code) and Android user space (CPU
> pinning with `taskset`, and our thermal control). The kernel (Linux scheduler with
> Samsung's EMS module, cpufreq governor, cpusets) and the hardware are only observed. Measured on this phone:
> cluster layout, clocks, `cpu_capacity`, governor, cpusets, the thermal service's refresh
> interval and its skin thresholds (first throttling level 40 °C). From vendor documentation, not measured:
> core microarchitecture (in-order A520, out-of-order A720) and the cache hierarchy; the L2
> layout (*) is the SoC maker's configuration choice [arm102530, arm102517, arm102547].

## Still to do before submission

1. Done 8 Dec: scheduler and root checks recorded in PLATFORM.md (EAS state unreadable; Samsung EMS found).
2. Merge `docs/references-infrastructure.bib` into `paper/references.bib`.
3. The figure captions should say which facts were measured on this phone and which come from vendor documentation.
