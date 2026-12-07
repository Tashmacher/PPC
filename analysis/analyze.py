"""Performance analysis of a results folder written by runner/run.py.

Main measure: NPB's own run time (npb_time_s). For every configuration:
  n, median, IQR, min/max, coefficient of variation, speedup against a reference
  configuration of the same program (default: its 1-thread prime-core run),
  Shapiro-Wilk normality p-value, and, when hardware counters were recorded,
  IPC and the share of cycles stalled on memory.
Per program, also the relative speed of each core type (1-thread runs, prime = 1.00):
these are the weights for the strategy.
Heat is reported as a side column (max SoC temperature), not analysed.

Figures: box plot of run time per configuration, and a histogram with fitted normal
curve for each configuration (one figure per program).

Usage: python analyze.py ../results/<folder> [--ref-suffix "1T prime"]
Writes summary.csv, weights.csv and fig_*.png into the results folder.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


def summarise(df: pd.DataFrame, ref_suffix: str) -> pd.DataFrame:
    out = []
    for (prog, label), g in df.groupby(["program", "label"], sort=False):
        t = g["npb_time_s"].to_numpy()
        ref = df[(df.program == prog) & df.label.str.endswith(ref_suffix)]["npb_time_s"]
        row = {
            "program": prog, "label": label, "placement": g.placement.iloc[0],
            "threads": g.threads.iloc[0], "n": len(t), "all_verified": bool(g.verified.all()),
            "median_s": np.median(t), "q1_s": np.percentile(t, 25), "q3_s": np.percentile(t, 75),
            "min_s": t.min(), "max_s": t.max(), "cv_pct": 100 * t.std(ddof=1) / t.mean() if len(t) > 1 else np.nan,
            "speedup_vs_ref": ref.median() / np.median(t) if len(ref) else np.nan,
            "shapiro_p": stats.shapiro(t).pvalue if len(t) >= 3 and t.std() > 0 else np.nan,
            "max_AP_c": g["max_AP"].max() if "max_AP" in g else np.nan,
        }
        if "cpu-cycles" in g and g["cpu-cycles"].notna().all():
            cyc, ins = g["cpu-cycles"].astype(float), g["instructions"].astype(float)
            row["ipc"] = (ins / cyc).median()
            row["mem_stall_pct"] = (100 * g["raw-stall-backend-mem"].astype(float) / cyc).median()
        out.append(row)
    return pd.DataFrame(out)


def weights(summary: pd.DataFrame) -> pd.DataFrame:
    """Relative speed of one core of each type, from the 1-thread runs (prime = 1.00)."""
    rows = []
    one = summary[summary.threads == 1]
    for prog, g in one.groupby("program"):
        prime = g[g.placement == "prime"].median_s
        if prime.empty:
            continue
        for _, r in g.iterrows():
            rows.append({"program": prog, "core": r.placement, "median_s": r.median_s,
                         "weight": prime.iloc[0] / r.median_s})
    return pd.DataFrame(rows)


def figures(df: pd.DataFrame, folder: Path) -> None:
    # one figure per benchmark (label's first word, e.g. EP / CG), so the original and
    # modified binaries of the same benchmark appear side by side
    df = df.assign(group=df.label.str.split().str[0])
    for prog, g in df.groupby("group"):
        labels = list(dict.fromkeys(g.label))
        data = [g[g.label == l].npb_time_s.to_numpy() for l in labels]
        fig, ax = plt.subplots(figsize=(8, 0.5 * len(labels) + 1.5))
        ax.boxplot(data, orientation="horizontal", tick_labels=labels)
        ax.set_xscale("log")
        ax.set_xlabel("NPB run time (s, log scale)")
        ax.set_title(f"{prog}: run time per configuration")
        fig.tight_layout()
        fig.savefig(folder / f"fig_box_{prog}.png", dpi=150)
        plt.close(fig)

        cols = 4
        rows = -(-len(labels) // cols)
        fig, axes = plt.subplots(rows, cols, figsize=(3.2 * cols, 2.6 * rows), squeeze=False)
        for ax, l, t in zip(axes.flat, labels, data):
            ax.hist(t, bins="auto", density=True, alpha=0.6)
            if len(t) > 1 and t.std() > 0:
                x = np.linspace(t.min() - t.std(), t.max() + t.std(), 100)
                ax.plot(x, stats.norm.pdf(x, t.mean(), t.std(ddof=1)))
            ax.set_title(l, fontsize=8)
            ax.tick_params(labelsize=7)
        for ax in list(axes.flat)[len(labels):]:
            ax.axis("off")
        fig.suptitle(f"{prog}: distribution of run time with fitted normal curve")
        fig.tight_layout()
        fig.savefig(folder / f"fig_hist_{prog}.png", dpi=150)
        plt.close(fig)


def a12(x: np.ndarray, y: np.ndarray) -> float:
    """Vargha-Delaney A12: probability that a run of x is slower than a run of y
    (0.5 = no difference; > 0.71 or < 0.29 is conventionally a large effect)."""
    gt = (x[:, None] > y[None, :]).sum()
    eq = (x[:, None] == y[None, :]).sum()
    return (gt + 0.5 * eq) / (len(x) * len(y))


def compare(df: pd.DataFrame, n_boot: int = 10000, seed: int = 1) -> pd.DataFrame:
    """All pairs of strategies within each group (group = label's first word, e.g. EP / CG).

    Two-sided Mann-Whitney U (no normality assumption), Holm correction over all pairs,
    A12 effect size, and the speedup (median_x / median_y) with a bootstrap 95% CI.
    """
    rng = np.random.default_rng(seed)
    rows = []
    df = df.assign(group=df.label.str.split().str[0])
    for grp, g in df.groupby("group", sort=False):
        labels = list(dict.fromkeys(g.label))
        for i in range(len(labels)):
            for j in range(i + 1, len(labels)):
                x = g[g.label == labels[i]].npb_time_s.to_numpy()
                y = g[g.label == labels[j]].npb_time_s.to_numpy()
                p = stats.mannwhitneyu(x, y, alternative="two-sided").pvalue
                boots = [np.median(rng.choice(x, len(x))) / np.median(rng.choice(y, len(y)))
                         for _ in range(n_boot)]
                rows.append({"group": grp, "x": labels[i], "y": labels[j],
                             "median_x_s": np.median(x), "median_y_s": np.median(y),
                             "speedup_y_over_x": np.median(x) / np.median(y),
                             "ci95_low": np.percentile(boots, 2.5), "ci95_high": np.percentile(boots, 97.5),
                             "mann_whitney_p": p, "a12_x_slower": a12(x, y)})
    out = pd.DataFrame(rows)
    if len(out):  # Holm step-down correction
        order = np.argsort(out.mann_whitney_p.to_numpy())
        m, running = len(out), 0.0
        holm = np.empty(m)
        for rank, idx in enumerate(order):
            running = max(running, min(1.0, (m - rank) * out.mann_whitney_p.iloc[idx]))
            holm[idx] = running
        out["p_holm"] = holm
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--ref-suffix", default="1T prime")
    a = ap.parse_args()
    df = pd.read_csv(a.folder / "raw.csv")
    bad = df[~df.verified]
    if len(bad):
        print(f"WARNING: {len(bad)} runs failed verification and are excluded")
    df = df[df.verified].copy()
    df["npb_time_s"] = df["npb_time_s"].astype(float)

    s = summarise(df, a.ref_suffix)
    w = weights(s)
    s.to_csv(a.folder / "summary.csv", index=False)
    w.to_csv(a.folder / "weights.csv", index=False)
    figures(df, a.folder)
    pd.set_option("display.width", 200)
    cols = ["label", "n", "median_s", "q1_s", "q3_s", "cv_pct", "speedup_vs_ref", "shapiro_p",
            "ipc", "mem_stall_pct", "max_AP_c"]
    print(s[[c for c in cols if c in s]].round(3).to_string(index=False))
    if len(w):
        print("\nCore weights (1 thread, prime = 1.00):")
        print(w.round(3).to_string(index=False))
    c = compare(df)
    c.to_csv(a.folder / "tests.csv", index=False)
    print("\nPairwise comparisons (speedup = how many times faster y is than x):")
    print(c.drop(columns=["group"]).to_string(index=False, float_format=lambda v: f"{v:.4g}"))


if __name__ == "__main__":
    main()
