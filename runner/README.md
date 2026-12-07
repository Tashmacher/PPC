# Experiment runner

`run.py` runs on the laptop and drives the phone over adb. One command runs a whole plan.

```
python run.py plans/<plan>.json --out ../results/<new-folder>
python run.py plans/<plan>.json --out x --dry-run     # show order and phone commands only
```

Before a run: phone connected (`adb devices` shows `device`), binaries pushed
(`adb push ../build/bin /data/local/tmp/npb/`; the runner refuses to start if the phone's copies
differ from `build/bin`), no apps open on the phone.

## What one run does

1. **Cool down**: waits at least `min_wait_s`, then until skin ≤ `skin_max` and SoC (`AP`) ≤
   `ap_max` (or `max_wait_s` has passed; the wait is recorded).
2. Records temperatures, battery level/temperature/charging and screen state.
3. Starts the benchmark: `env OMP_NUM_THREADS=T [OMP_PROC_BIND=true OMP_PLACES=threads] [taskset MASK] [simpleperf stat …] ./prog`.
4. Every `sample_interval_s` (0.5 s) reads the three cluster clocks and the thermal service; with a
   `controller`, moves all the program's threads to `hot_mask` when `sensor` ≥ `hot`, and back
   when ≤ `cool` (approach C2).
5. Keeps sampling `post_window_s` (12 s) after the run, because the thermal service refreshes only
   every ~8–10 s (see PLATFORM.md).
6. Appends one row to `raw.csv`, its samples to `samples.csv`.

All (configuration, repetition) pairs run in one random order fixed by `seed`. The output folder
must not exist, so earlier data is never overwritten. `env.json` records the phone build, kernel,
governors, capacities, NDK, NPB commit, SHA-256 of every binary, battery/screen state and the plan.

## Plan file

| Key | Meaning |
|---|---|
| `repetitions`, `seed` | runs per configuration; random order |
| `cooldown` | `skin_max`, `ap_max` (°C), `min_wait_s`, `max_wait_s` |
| `sample_interval_s`, `post_window_s`, `max_runtime_s` | sampling and limits |
| `configs[]` | one entry per configuration (below) |

| Config key | Meaning |
|---|---|
| `label` | name used in the analysis |
| `program` | binary in `build/bin`, e.g. `cg.B` |
| `placement` | `default` (no taskset: Android decides — approach A), `little` 0–2, `mid` 3–6, `prime` 7, `midprime` 3–7, `all` 0–7, `little1` 0, `mid1` 3 |
| `mask` | explicit hex CPU mask instead of `placement` |
| `threads` | `OMP_NUM_THREADS` (always set; NPB's own "Total threads" line is not reliable) |
| `bind` | pin one thread per core (`OMP_PROC_BIND=true OMP_PLACES=threads`; `cores` is wrong on this phone, see PLATFORM.md) |
| `env` | extra environment variables |
| `counters` | wrap in `simpleperf stat` (cycles, instructions, memory-stall cycles, cache misses; user space only) |
| `controller` | `{"sensor": "SKIN", "hot": 37, "cool": 35, "hot_mask": "78"}` |

## Output columns (raw.csv, main ones)

`npb_time_s` (the benchmark's own timing — the main measure), `verified`, `wall_s`,
`before_/after_/max_{AP,SKIN,BATTERY}`, `max_thermal_status`, `mean_mhz_*` / `min_mhz_*` per
cluster (during the run), counters, `controller_events`, `cooldown_wait_s`, battery and screen state.

## Known limits

- Temperature refreshes every ~8–10 s: per-run rises are meaningful only for long runs (class B).
- The controller can react up to ~10 s late; moving threads costs their private-cache contents.
- Moving T threads onto fewer than T cores puts two threads on one core; with OpenMP barriers
  that can be slow. Choose `hot_mask` with that in mind.
- Sampling itself uses a little CPU on the phone (`dumpsys` ≈ 0.1 s every 0.5 s).
- Screen state is recorded, not controlled; the phone stays on USB power (charging heats the battery).

## Plans

- `smoke.json` — checks every feature in ~3 min. Not data.
- `profile.json` — phase 1: each program on each core type/cluster, with counters (80 runs, est. 30–45 min).
