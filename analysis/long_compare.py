"""Tests 5 and 6: B and A each run EP class B back-to-back for one hour.

Writes long_compare.csv (per-window summary) and fig_long_ab.png into the output folder:
three stacked panels on one time axis (run time, skin temperature, prime-cluster clock).
Each strategy is one block: the comparison is descriptive (docs/methodology-replication.md).

Usage:
  python long_compare.py ../results/test5-long-b-2026-12-08 ../results/test6-long-a-2026-12-08 --out ../results/long-ab-2026-12-08
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

# Categorical slots 1 and 2 of the validated reference palette (adjacent pair passes CVD checks).
COLORS = {"B": "#257de0", "A": "#f47230"}
TEXT, GRID = "#191919", "#e6e6e6"
WINDOWS = [(0, 10), (10, 20), (20, 25), (25, 30), (30, 40), (40, 50), (50, 60)]


def load(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = pd.read_csv(folder / "raw.csv")
    smp = pd.read_csv(folder / "samples.csv")
    t0 = smp.phone_ns.min()
    smp["minute"] = (smp.phone_ns - t0) / 6e10
    start = smp.groupby("run_id").minute.min().rename("minute")
    raw = raw.merge(start, left_on="run_id", right_index=True)
    return raw, smp


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("b_folder", type=Path)
    ap.add_argument("a_folder", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    data = {"B": load(a.b_folder), "A": load(a.a_folder)}

    rows = []
    for name, (raw, smp) in data.items():
        run = smp[smp.phase == "run"]
        for lo, hi in WINDOWS:
            r = raw[(raw.minute >= lo) & (raw.minute < hi)]
            s = run[(run.minute >= lo) & (run.minute < hi)]
            rows.append({"strategy": name, "from_min": lo, "to_min": hi, "runs": len(r),
                         "runs_per_min": round(len(r) / (hi - lo), 2),
                         "median_run_s": r.npb_time_s.median(),
                         "skin_min_c": s.SKIN.min(), "skin_max_c": s.SKIN.max(), "ap_max_c": s.AP.max(),
                         "prime_mhz_mean": round(s.mhz_prime.mean()), "mid_mhz_mean": round(s.mhz_mid.mean()),
                         "little_mhz_mean": round(s.mhz_little.mean()),
                         "max_thermal_status": s.status.max()})
        first_hour = raw[raw.minute < 60]
        rows.append({"strategy": name, "from_min": 0, "to_min": 60, "runs": len(first_hour),
                     "runs_per_min": round(len(first_hour) / 60, 2),
                     "median_run_s": first_hour.npb_time_s.median(),
                     "skin_min_c": smp.SKIN.min(), "skin_max_c": smp.SKIN.max(), "ap_max_c": smp.AP.max(),
                     "prime_mhz_mean": round(run.mhz_prime.mean()), "mid_mhz_mean": round(run.mhz_mid.mean()),
                     "little_mhz_mean": round(run.mhz_little.mean()), "max_thermal_status": smp.status.max()})
    summ = pd.DataFrame(rows)
    summ.to_csv(a.out / "long_compare.csv", index=False)

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#999999", "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT, "text.color": TEXT})
    fig, axes = plt.subplots(3, 1, figsize=(7, 7.2), sharex=True)
    for name in ("B", "A"):
        raw, smp = data[name]
        run = smp[smp.phase == "run"].copy()
        c = COLORS[name]
        n = (raw.minute < 60).sum()
        label = {"B": "B, performance placement", "A": "A, Android default"}[name]
        axes[0].plot(raw.minute, raw.npb_time_s, color=c, lw=0, marker="o", ms=2.5, label=label)
        axes[1].plot(smp.minute, smp.SKIN, color=c, lw=2, label=label)
        # 60-sample (about 1 min) rolling mean: the 1 s clock samples jump between steps
        axes[2].plot(run.minute, run.mhz_prime.rolling(60, min_periods=10).mean(), color=c, lw=2, label=label)
        # direct labels inside the plot, above (B) and below (A) the plateaus
        y = {"B": 38.9, "A": 36.2}[name]
        axes[1].text(44, y, f"{name}: {n} runs in the first 60 min", fontsize=8, color=TEXT)
    axes[1].axhline(40, ls="--", lw=1, color="#666666")
    axes[1].text(1, 40.2, "Android LIGHT throttling level (40 °C)", fontsize=7.5, color="#666666")
    axes[1].axhline(38, ls=":", lw=1, color="#666666")
    axes[1].text(1, 38.3, "≈38 °C: held by the phone's own clock control", fontsize=7.5, color="#666666")
    axes[1].set_ylim(24.5, 41)

    axes[0].set_ylabel("run time (s)")
    axes[1].set_ylabel("skin (°C)")
    axes[2].set_ylabel("prime clock,\n1-min mean (MHz)")
    axes[2].set_xlabel("minutes since start of the block (back-to-back runs, no cooldown)")
    axes[0].set_title("EP class B for one hour: B (Test 5) vs A (Test 6), one block each", fontsize=10)
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].legend(loc="center right", frameon=False, fontsize=8)
    axes[2].set_xlim(0, 66)
    fig.tight_layout()
    fig.savefig(a.out / "fig_long_ab.png", dpi=200)
    fig.savefig(a.out / "fig_long_ab.pdf")
    print(summ.to_string(index=False))


if __name__ == "__main__":
    main()
