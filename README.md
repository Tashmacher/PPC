# Placing parallel work on a heterogeneous phone CPU (PPC, FCUL)

Study of how core placement and work splitting of OpenMP programs (NAS Parallel Benchmarks EP and CG, NPB-CPP) affect performance and heat on a Samsung Galaxy A57 (3x Cortex-A520, 4x Cortex-A720 2.6 GHz, 1x A720 2.91 GHz). The experiments are driven from a laptop over adb.

## Folder map

- `PLATFORM.md` - the phone and how it was measured
- `LITERATURE.md` - literature notes
- `build/` - cross-compilation of the benchmarks for Android (`build.py`, `config/`, `params/`)
- `runner/` - experiment runner (`run.py`) and plan files (see `runner/README.md`)
- `analysis/` - analysis scripts for the result folders
- `src-modified/` - modified EP and CG with a run-time selectable work split (see `src-modified/CHANGES.md`)
- `results/` - raw data and notes of each experiment
- `docs/` - diagrams
- `vendor/NPB-CPP` - the unmodified NPB-CPP benchmarks (git submodule)

## Quick start

```
git submodule update --init
python build/build.py                     # needs Android NDK r30
adb push build/bin /data/local/tmp/npb/   # push the binaries to the phone
python runner/run.py runner/plans/<plan>.json --out results/<new>
python analysis/analyze.py results/<folder>
```

The runner needs the phone connected (`adb devices` shows `device`) and refuses to start if the binaries on the phone differ from `build/bin`. The output folder must not already exist.
