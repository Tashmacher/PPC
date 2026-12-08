# Platform: measured on the device (29 Nov 2026, via adb)

| Item | Value |
|---|---|
| Phone | Samsung Galaxy A57, model SM-A576B |
| SoC | Samsung `s5e8865` (Exynos) |
| Android | 17 (SDK 37), kernel 6.12.69-android16 |
| RAM | 7.3 GB (MemTotal 7 609 632 kB) |
| Frequency governor | `energy_aware` on all clusters |

## Cores

`CPU part` from `/proc/cpuinfo`: `0xd80` = Cortex-A520, `0xd81` = Cortex-A720.
`cpu_capacity` is the kernel's own relative speed rating (fastest core = 1024).

| Cluster (cpufreq policy) | CPUs | Core | Max clock | Min clock | Capacity | Freq. steps |
|---|---|---|---|---|---|---|
| Little (`policy0`) | 0, 1, 2 | Cortex-A520 | 1.95 GHz | 533 MHz | 358 | 15 |
| Mid (`policy3`) | 3, 4, 5, 6 | Cortex-A720 | 2.60 GHz | 533 MHz | 914 | 22 |
| Prime (`policy7`) | 7 | Cortex-A720 | 2.91 GHz | 720 MHz | 1024 | 24 |

By the kernel's rating a little core does about 35% of the prime core's work and a mid core
about 89%. Total capacity: 3×358 + 4×914 + 1024 = 5 754.

## Caches

`/sys/devices/system/cpu/cpu*/cache` reports private L1 per core, but L2 *and* L3 as shared by
all CPUs 0–7, with no sizes. A private-per-core L2 is normal for the A720, so the L2 entry looks
unreliable on this kernel. **Do not use sysfs for cache sharing on this phone**; if it matters,
measure it.

## Android cpusets (which CPUs each process group may use)

| Group | CPUs |
|---|---|
| `top-app`, `foreground_window`, `foreground-boost`, `midground`, `restricted`, `camera-daemon` | 0–7 |
| `foreground` | 0–6 (no prime core) |
| `dexopt` | 0–6 |
| `sf` (SurfaceFlinger, display) | 3–6 |
| `background`, `system-background` | 0–2 (little cores only) |

A process started from `adb shell` is in the root cpuset (`/`) with affinity mask `ff`, i.e. it
may use all 8 CPUs, so affinity set by `taskset` is not narrowed further by Android.

## OpenMP thread pinning: use `OMP_PLACES=threads`, not `cores`

`topology/core_id` restarts at 0 in every cluster (CPUs 0, 3 and 7 all report core 0). LLVM's
OpenMP runtime (NDK r30) reads this as one physical core with 3 hardware threads
(`KMP_AFFINITY=verbose`: "1 socket x 4 cores/socket x 3 threads/core") and builds 4 mixed "cores":
{0,3,7}, {1,4}, {2,5}, {6}. With `OMP_PLACES=cores` and 8 threads, two threads were bound to CPU 6
alone and the others to sets mixing little, mid and prime cores. `OMP_PLACES=threads` gives one
place per CPU; verified 6 Dec: threads on CPUs 0–7 (8 threads) and 3–7 (5 threads), identical
across runs. Profile results of 5 Dec for "8T all bound" and "5T mid+prime" used the wrong places
and must be re-measured; "3T little" and "4T mid" were unaffected (one CPU per place inside those masks).

## Scheduler and governor: Linux + Samsung EMS, not plain EAS (checked 8 Dec 2026)

Raw output: `results/platform-checks-2026-12-08/scheduler-and-root.txt`.

- The kernel is built with Linux's Energy Aware Scheduling support (`CONFIG_ENERGY_MODEL=y`,
  the sysctl `sched_energy_aware` exists), but whether it is active cannot be read from adb:
  `cat /proc/sys/kernel/sched_energy_aware` → *Permission denied*.
- The cpufreq governor is Samsung's `energy_aware` (driver `exynos_cpufreq`), although
  `schedutil` is available. The kernel documentation states that using EAS with any governor
  other than schedutil is not supported (docs.kernel.org, "Energy Aware Scheduling", §6.4).
- Samsung's vendor scheduler module `ems` is loaded (`/proc/modules`; `/sys/kernel/ems` →
  `/sys/devices/platform/ems`). It has its own energy tables (`energy_table/`), per-cluster
  groups matching the cpufreq policies (`ego/coregroup0`, `coregroup3`, `coregroup7`) and
  tuning (`emstune`). Most of its files are not readable without root.
- **So:** thread placement that we do not pin is decided by the Linux scheduler together with
  Samsung's EMS module; call it that, not "EAS". `cpu_capacity` 358/914/1024 is still the
  kernel's own rating and is what both use.

## Root is needed to change kernel settings (checked 8 Dec 2026)

adb runs as `uid=2000(shell)`, SELinux context `u:r:shell:s0`, no `su`. Writing the *current*
value back (so nothing could change) is refused:
`echo energy_aware > /sys/devices/system/cpu/cpufreq/policy0/scaling_governor` → *Permission
denied*, exit 1 (the file is `-rw-r--r-- root root`). The same holds for
`/proc/sys/kernel/sched_energy_aware`. The study therefore acts only through process
affinity (`taskset`) and the program's own threads (OpenMP), which need no privileges.

## Tools on the device

`taskset`, `nproc`, `simpleperf` (hardware counters), `dalvikvm` / `app_process` (Android
runtime, runs `.dex`, not `.jar`). No Python, no C compiler, no desktop JVM.

## Thermal

Readable through `dumpsys thermalservice` (the sysfs thermal zones are not readable from the
shell). At rest: SoC (`AP`) 31.4 °C, skin 32.7 °C, battery 28.1 °C. Temperatures must be
recorded around every run.

**Skin thresholds (corrected 8 Dec 2026).** The HAL reports the skin's hot thresholds as
`[38.0, 40.0, 42.0, 45.0, 47.0, 60.0, 90.0]` (raw output:
`results/platform-checks-2026-12-08/thermal-thresholds.txt`). Android's thermal HAL defines this
array as one value per `ThrottlingSeverity` level, *starting with NONE*
(`TemperatureThreshold.aidl`, `ThrottlingSeverity.aidl` in AOSP `hardware/interfaces/thermal/aidl`):

| Level | NONE | LIGHT | MODERATE | SEVERE | CRITICAL | EMERGENCY | SHUTDOWN |
|---|---|---|---|---|---|---|---|
| Skin ≥ | 38 °C | **40 °C** | 42 °C | 45 °C | 47 °C | 60 °C | 90 °C |

So Android's first throttling level (thermal status 1, LIGHT) is **40 °C**, not 38 °C. The 38 °C
value sits in the NONE slot, which the interface does not use for throttling (AOSP leaves it NaN).
Until 8 Dec this file said "throttling starts at 38 °C"; that was a misreading, and the plans and
`env.json` files of Tests 2–4 repeat it in their "purpose" text (left unchanged as a record).

**What actually limits sustained load.** In Test 5 (B for 60 min) the thermal status stayed 0
throughout, even at a skin peak of 38.5 °C, but the phone's own frequency control (Samsung's
governor / EMS, below Android's status levels) began trimming the prime cluster's clock at
about 37 °C (minute ~21) and then held the skin at 38.0–38.2 °C. Thermal status is therefore
not a valid indicator of throttling on this phone: use the cluster clocks and the run time.
That the vendor control targets 38 °C (the NONE-slot value) is a plausible guess, not verified.

**Read the right section.** `dumpsys thermalservice` prints a "Cached temperatures" section
first, which is not refreshed during a run (it stayed at 32.8 °C through a 78 s full-load run on
5 Dec). Live values are under **"Current temperatures from HAL"**; parse only that section.

**Refresh rate.** Even the HAL values (and `dumpsys hardware_properties`, which shows the same
numbers) update only about every **8–10 s**: under a 12 s full load the SoC (`AP`) reading changed
at 11 s and 19 s (21.1 → 26.1 → 23.0 °C). `/sys/class/thermal` is not readable from the shell.
So temperature is coarse: per-run rises are visible only for runs of tens of seconds, the runner
keeps sampling 12 s after each run, and a thermal controller reacts with up to ~10 s delay.
Cluster clocks (`scaling_cur_freq`) are live.
