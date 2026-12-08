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
   With a `guard` (sustained plans only), the decision is made *before* each run instead: the
   predictive guard (`guard.py`) projects the sensor `horizon_s` ahead from the last `window_s`
   of the block and, if the projection reaches the limit, starts the run on `hot_mask` (no
   mid-run migration). See `guard.py` for the rule and why it forecasts a short horizon.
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
| `guard` | `{"sensor": "SKIN", "limit": 38, "horizon_s": 180, "window_s": 300, "warmup_s": 180, "model": "exp", "hot_mask": "7f"}` (also `margin` 0.2, `emergency` 0.5, `release_drop` 2.0, `confirm` 2) |

## Output columns (raw.csv, main ones)

`npb_time_s` (the benchmark's own timing — the main measure), `verified`, `wall_s`,
`before_/after_/max_{AP,SKIN,BATTERY}`, `max_thermal_status`, `mean_mhz_*` / `min_mhz_*` per
cluster (during the run), counters, `controller_events`, `guard_engaged` / `guard_T_now` / `guard_slope_c_per_min` /
`guard_T_proj` / `guard_reason` (the guard's decision before the run), `cooldown_wait_s`,
battery and screen state.

## Known limits

- Temperature refreshes every ~8–10 s: per-run rises are meaningful only for long runs (class B).
- The controller can react up to ~10 s late; moving threads costs their private-cache contents.
- The guard decides per run (every ~10 s for EP class B); within a run it does not act. Its
  projection is checked offline with `analysis/guard_replay.py` on recorded blocks.
- Moving T threads onto fewer than T cores puts two threads on one core; with OpenMP barriers
  that can be slow. Choose `hot_mask` with that in mind.
- Sampling itself uses a little CPU on the phone (`dumpsys` ≈ 0.1 s every 0.5 s).
- Screen state is recorded, not controlled; the phone stays on USB power (charging heats the battery).

## Plans

- `smoke.json` — checks every feature in ~3 min. Not data.
- `profile.json` — phase 1: each program on each core type/cluster, with counters (80 runs, est. 30–45 min).
