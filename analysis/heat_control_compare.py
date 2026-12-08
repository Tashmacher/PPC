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

# Paper-wide strategy colours: B blue, A orange (not drawn here), C aqua, G36 crimson.
# #6a4ce2 failed CVD/normal separation against B; #c2185b passes with {B, A, C}.
COLORS = {"B": "#257de0", "C": "#00b894", "G36": "#c2185b"}
TEXT, GRID, REF = "#191919", "#e6e6e6", "#666666"
SHORT = {"B": "B, no control", "C": "C, reactive", "G36": "G36, predictive"}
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

    plt.rcParams.update({"font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "legend.fontsize": 7, "axes.edgecolor": "#999999", "axes.linewidth": 0.6,
                         "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.major.width": 0.6,
                         "ytick.major.width": 0.6, "axes.labelcolor": TEXT, "xtick.color": TEXT,
                         "ytick.color": TEXT, "text.color": TEXT})
    fig, axes = plt.subplots(2, 1, figsize=(3.4, 3.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.25]})
    for k in ("B", "C", "G36"):
        raw, smp = data[k]
        c = COLORS[k]
        axes[0].plot(raw.minute, raw.npb_time_s, lw=0, marker="o", ms=1.8, mew=0, color=c, label=SHORT[k])
        axes[1].plot(smp.minute, smp.SKIN, lw=1.1, color=c, label=SHORT[k])
    axes[1].axhline(38, ls=":", lw=0.8, color=REF)
    axes[1].text(0.3, 38.12, "≈38 °C vendor hold", fontsize=7, color=REF, va="bottom")
    axes[1].axhline(36, ls="--", lw=0.8, color=REF)
    axes[1].text(0.3, 36.12, "36 °C limit (C, G36)", fontsize=7, color=REF, va="bottom")
    g, gs = data["G36"]
    eng = g[g.guard_engaged.astype(str) == "True"].minute.min()
    for ax in axes:
        ax.axvline(eng, color=COLORS["G36"], lw=0.7, alpha=0.7)
    ey = gs.iloc[(gs.minute - eng).abs().argsort().iloc[0]].SKIN
    axes[1].plot([eng], [ey], marker="v", ms=4.5, color=COLORS["G36"], mec="white", mew=0.5, zorder=5)
    axes[0].text(eng - 0.3, 10.6, f"G36 engages\n(min {eng:.1f})", ha="right", fontsize=7, color=COLORS["G36"], va="center")
    axes[0].set_ylabel("run time (s)")
    axes[1].set_ylabel("skin (°C)")
    axes[1].set_xlabel("minutes since block start")
    axes[1].set_ylim(24.5, 39.6)
    for ax in axes:
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[1].legend(loc="lower right", frameon=False, handlelength=1.4, borderaxespad=0.2, labelspacing=0.25)
    axes[1].set_xlim(0, 21)
    axes[1].set_xticks([0, 5, 10, 15, 20])
    fig.tight_layout(pad=0.3, h_pad=0.4)
    fig.savefig(a.out / "fig_heat_control.png", dpi=300)
    fig.savefig(a.out / "fig_heat_control.pdf")

if __name__ == "__main__":
    main()
