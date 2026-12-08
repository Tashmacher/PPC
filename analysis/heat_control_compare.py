"""Experiment III: reactive vs predictive heat control (Test 3's C, Test 4's B and G36).

Two stacked panels on one time axis: run time per run and skin temperature.
Each strategy is one block, so the comparison is descriptive.

Writes heat_control.csv (one row per block) and fig_heat_control.png/pdf (the paper's
Experiment III figure). See docs/methodology-replication.md for why this is descriptive.

Usage:
  python heat_control_compare.py ../results/test3-long-2026-12-07 ../results/test4-guard-2026-12-08 --out ../results/heat-control-2026-12-08
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

# Categorical slots 1-3 of the validated reference palette (all pairs pass CVD checks).
COLORS = {"B": "#257de0", "C": "#f47230", "G36": "#00b894"}
TEXT, GRID, REF = "#191919", "#e6e6e6", "#666666"
NAMES = {"B": "B, all cores, no control",
         "C": "C, reactive: move threads at 36 °C",
         "G36": "G36, predictive: start without prime"}


def load(folder: Path, label_part: str):
    raw = pd.read_csv(folder / "raw.csv")
    smp = pd.read_csv(folder / "samples.csv")
    raw = raw[raw.label.str.contains(label_part, regex=False)].copy()
    smp = smp[smp.run_id.isin(raw.run_id) | (smp.phase != "run")]
    run_smp = smp[smp.run_id.isin(raw.run_id)]
    t0 = run_smp.phone_ns.min()
    run_smp = run_smp.assign(minute=(run_smp.phone_ns - t0) / 6e10)
    start = run_smp.groupby("run_id").minute.min().rename("minute")
    raw = raw.merge(start, left_on="run_id", right_index=True).sort_values("minute")
    return raw, run_smp


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("test3", type=Path)
    ap.add_argument("test4", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    data = {"B": load(a.test4, "B performance"),
            "C": load(a.test3, "C heat-aware"),
            "G36": load(a.test4, "G36")}

    rows = []
    for k, (raw, smp) in data.items():
        moved = raw.controller_events.fillna("").astype(str).str.len() > 2 if "controller_events" in raw else None
        no_prime = raw.get("guard_engaged", pd.Series(False, index=raw.index)).astype(str) == "True"
        rows.append({"block": k, "runs": len(raw), "start_skin": smp.SKIN.iloc[0], "max_skin": smp.SKIN.max(),
                     "median_s": raw.npb_time_s.median(), "total_s": round(raw.npb_time_s.sum(), 1),
                     "block_min": round(raw.minute.max() + raw.npb_time_s.iloc[-1] / 60, 1),
                     "runs_moved_midrun": int(moved.sum()) if moved is not None else 0,
                     "first_move_min": round(raw.minute[moved].min(), 1) if moved is not None and moved.any() else None,
                     "runs_without_prime_from_start": int(no_prime.sum()),
                     "first_no_prime_min": round(raw.minute[no_prime].min(), 1) if no_prime.any() else None,
                     "last5min_skin_mean": round(smp[smp.minute > smp.minute.max() - 5].SKIN.mean(), 1)})
    summ = pd.DataFrame(rows)
    summ.to_csv(a.out / "heat_control.csv", index=False)
    print(summ.to_string(index=False))

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#999999", "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT, "text.color": TEXT})
    fig, axes = plt.subplots(2, 1, figsize=(7, 5.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.2]})
    for k in ("B", "C", "G36"):
        raw, smp = data[k]
        c = COLORS[k]
        axes[0].plot(raw.minute, raw.npb_time_s, lw=0, marker="o", ms=3, color=c, label=NAMES[k])
        axes[1].plot(smp.minute, smp.SKIN, lw=2, color=c, label=NAMES[k])
    axes[1].axhline(38, ls=":", lw=1, color=REF)
    axes[1].text(0.3, 38.15, "≈38 °C: phone's own clock control holds the skin (one-hour run)",
                 fontsize=7.5, color=REF)
    axes[1].axhline(36, ls="--", lw=1, color=REF)
    axes[1].text(0.3, 36.15, "36 °C: limit of C and G36", fontsize=7.5, color=REF)
    g = data["G36"][0]
    eng = g[g.guard_engaged.astype(str) == "True"].minute.min()
    for ax in axes:
        ax.axvline(eng, color=COLORS["G36"], lw=1, alpha=0.6)
    axes[0].text(eng + 0.2, 10.35, f"G36 engages\n(minute {eng:.1f})", fontsize=7.5, color=TEXT)
    axes[0].set_ylabel("run time (s)")
    axes[1].set_ylabel("skin (°C)")
    axes[1].set_xlabel("minutes since start of the block (back-to-back runs, no cooldown)")
    axes[1].set_ylim(24.5, 39)
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[1].legend(loc="lower right", frameon=False, fontsize=8)
    axes[1].set_xlim(0, 23)
    fig.tight_layout()
    fig.savefig(a.out / "fig_heat_control.png", dpi=200)
    fig.savefig(a.out / "fig_heat_control.pdf")


if __name__ == "__main__":
    main()
