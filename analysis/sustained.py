"""Analysis of a sustained-load results folder (runner plan with "order": "sustained", Test 2).

Each strategy ran N times back-to-back with no cooldown. For each strategy:
  run time per run number (does it slow down as heat builds?), first/last-10 medians,
  total time and throughput, temperature at start/end, rise per minute and per run,
  thermal status, controller moves, and the clocks over the session.
Plus the same pairwise tests as analyze.py (Mann-Whitney, Holm, A12, bootstrap CI).

Usage: python sustained.py ../results/<folder>
Writes sustained_summary.csv, tests.csv and fig_sustained_*.png into the folder.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analyze import compare


def guard_engaged(g: pd.DataFrame) -> pd.Series:
    """Runs that the predictive guard started without the prime core (False if no guard)."""
    if "guard_engaged" not in g:
        return pd.Series(False, index=g.index)
    return g.guard_engaged.astype(str).str.lower() == "true"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    a = ap.parse_args()
    raw = pd.read_csv(a.folder / "raw.csv")
    smp = pd.read_csv(a.folder / "samples.csv")
    raw["npb_time_s"] = raw["npb_time_s"].astype(float)
    labels = list(dict.fromkeys(raw.sort_values("order").label))

    # session clock: seconds since the first sample of each strategy's block
    smp = smp.merge(raw[["run_id", "label"]], on="run_id")
    smp["session_s"] = smp.groupby("label").phone_ns.transform(lambda s: (s - s.min()) / 1e9)

    rows = []
    for l in labels:
        g = raw[raw.label == l].sort_values("order")
        t = g.npb_time_s.to_numpy()
        s = smp[smp.label == l]
        minutes = s.session_s.max() / 60
        moved = g.controller_events.fillna("").str.len() > 0
        guarded = guard_engaged(g)
        rows.append({
            "label": l, "runs": len(t), "all_verified": bool(g.verified.all()),
            "median_s": np.median(t), "first10_median_s": np.median(t[:10]), "last10_median_s": np.median(t[-10:]),
            "slowdown_last_vs_first_pct": 100 * (np.median(t[-10:]) / np.median(t[:10]) - 1),
            "total_compute_s": t.sum(), "session_min": minutes, "runs_per_min": len(t) / minutes,
            "start_skin_c": g.before_SKIN.iloc[0], "end_skin_c": g.after_SKIN.iloc[-1], "max_skin_c": g.max_SKIN.max(),
            "max_ap_c": g.max_AP.max(),
            "skin_rise_c": g.after_SKIN.iloc[-1] - g.before_SKIN.iloc[0],
            "skin_rise_per_min": (g.after_SKIN.iloc[-1] - g.before_SKIN.iloc[0]) / minutes,
            "skin_rise_per_run": (g.after_SKIN.iloc[-1] - g.before_SKIN.iloc[0]) / len(t),
            "max_thermal_status": g.max_thermal_status.max(),
            "runs_with_controller_move": int(moved.sum()),
            "first_run_moved": int(np.argmax(moved.to_numpy())) + 1 if moved.any() else "",
            "runs_guard_without_prime": int(guarded.sum()),
            "first_run_guard_engaged": int(np.argmax(guarded.to_numpy())) + 1 if guarded.any() else "",
            "minute_guard_engaged": round((s[s.run_id == g.run_id.to_numpy()[np.argmax(guarded.to_numpy())]]
                                           .session_s.min()) / 60, 2) if guarded.any() else "",
            "start_battery_c": g.battery_temp_c.iloc[0], "precooldown_wait_s": g.cooldown_wait_s.iloc[0],
        })
    summ = pd.DataFrame(rows)
    summ.to_csv(a.folder / "sustained_summary.csv", index=False)

    # Each strategy is ONE block of back-to-back runs: runs inside a block are serially
    # correlated and block conditions (start temperature, order, room) are confounded with
    # the strategy, so these tests only describe the blocks; they are not valid inference
    # between strategies (docs/methodology-replication.md).
    tests = compare(raw) if len(labels) > 1 else pd.DataFrame()
    if len(tests):
        tests.insert(0, "scope", "descriptive: one block per strategy, runs not independent")
    tests.to_csv(a.folder / "tests.csv", index=False)

    # Figure 1: run time vs run number
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for l in labels:
        g = raw[raw.label == l].sort_values("order")
        n = np.arange(1, len(g) + 1)
        ax.plot(n, g.npb_time_s, marker="o", ms=3, label=l)
        moved = g.controller_events.fillna("").str.len().to_numpy() > 0
        if moved.any():
            ax.scatter(n[moved], g.npb_time_s.to_numpy()[moved], marker="x", color="black", zorder=3,
                       label=f"{l}: controller moved off prime")
        guarded = guard_engaged(g).to_numpy()
        if guarded.any():
            ax.axvline(n[np.argmax(guarded)], ls=":", lw=1, color=ax.lines[-1].get_color(),
                       label=f"{l}: guard starts runs without prime")
    ax.set_xlabel("run number (back-to-back, no cooldown)")
    ax.set_ylabel("NPB run time (s)")
    ax.set_title("Sustained load: run time as the phone heats up")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(a.folder / "fig_sustained_runtime.png", dpi=150)
    plt.close(fig)

    # Figure 2: skin and SoC temperature vs session time
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharex=True)
    for l in labels:
        s = smp[smp.label == l]
        axes[0].plot(s.session_s / 60, s.SKIN, label=l)
        axes[1].plot(s.session_s / 60, s.AP, label=l)
    axes[0].axhline(40, ls="--", color="red", lw=1, label="Android LIGHT throttling level (40 °C)")
    axes[0].axhline(38, ls="-.", color="orange", lw=1, label="vendor clock control holds ~38 °C (Test 5)")
    axes[0].axhline(36, ls=":", color="gray", lw=1, label="controller / G36 threshold (36 °C)")
    axes[0].set_title("Skin temperature")
    axes[1].set_title("SoC (AP) temperature")
    for ax in axes:
        ax.set_xlabel("minutes since start of the strategy's block")
        ax.set_ylabel("°C")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(a.folder / "fig_sustained_temperature.png", dpi=150)
    plt.close(fig)

    # Figure 3: clocks over the session (rolling median smooths the 1 s samples)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharex=True)
    for i, c in enumerate(["prime", "mid", "little"]):
        for l in labels:
            s = smp[(smp.label == l) & (smp.phase == "run")]
            axes[i].plot(s.session_s / 60, s[f"mhz_{c}"].rolling(15, min_periods=1).median(), label=l)
        axes[i].set_title(f"{c} cluster clock (rolling median)")
        axes[i].set_xlabel("minutes")
        axes[i].set_ylabel("MHz")
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(a.folder / "fig_sustained_clocks.png", dpi=150)
    plt.close(fig)

    # Figure 4: boxplot of all runs
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.boxplot([raw[raw.label == l].npb_time_s for l in labels], orientation="horizontal", tick_labels=labels)
    ax.set_xlabel("NPB run time (s)")
    ax.set_title("Sustained load: all runs per strategy")
    fig.tight_layout()
    fig.savefig(a.folder / "fig_sustained_box.png", dpi=150)
    plt.close(fig)

    pd.set_option("display.width", 250)
    print(summ.round(2).T.to_string())
    if len(tests):
        print("\nPairwise comparisons (DESCRIPTIVE ONLY: one block per strategy, runs not independent):")
        print(tests.drop(columns=["group", "scope"]).to_string(index=False, float_format=lambda v: f"{v:.4g}"))


if __name__ == "__main__":
    main()
