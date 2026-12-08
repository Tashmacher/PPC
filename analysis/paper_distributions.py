"""Distribution figures for the paper, following the course's plotting guidance
(box plots to compare distributions, violin plots where a distribution may be bimodal).

fig_exp1.pdf  Experiment I: box plot per strategy with every run overlaid.
fig_dist.pdf  Experiments II and III: violins of run time within each sustained block.

Usage (from the repository root):
  python analysis/paper_distributions.py --out paper/figures
Each input CSV can be overridden, e.g. --exp1 path/to/raw.csv.
"""
import argparse, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Paper-wide strategy colours (validated in heat_control_compare.py); G38 is a neutral grey.
COL = {"A": "#f47230", "B": "#257de0", "C": "#00b894", "G36": "#c2185b", "G38": "#6b6b6b"}
TXT, GRID, REF = "#191919", "#e6e6e6", "#666666"

ap = argparse.ArgumentParser()
ap.add_argument("--exp1", default="results/test1-isolated-2026-12-07/raw.csv")
ap.add_argument("--long-b", default="results/test5-long-b-2026-12-08/raw.csv")
ap.add_argument("--long-a", default="results/test6-long-a-2026-12-08/raw.csv")
ap.add_argument("--heat1", default="results/test3-long-2026-12-07/raw.csv")
ap.add_argument("--heat2", default="results/test4-guard-2026-12-08/raw.csv")
ap.add_argument("--out", default="paper/figures")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans", "text.color": TXT,
    "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.edgecolor": TXT,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "pdf.fonttype": 42})


def style(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)


def load(path):
    d = pd.read_csv(path)
    d = d[d.npb_time_s.notna()]
    return d[d.verified.astype(str).str.lower() == "true"]


def box(ax, pos, v, color, width=0.55):
    """Box (IQR) with median line and 1.5 IQR whiskers; fliers are not drawn because every run is overlaid."""
    b = ax.boxplot([v], positions=[pos], widths=width, whis=1.5, showfliers=False, patch_artist=True,
                   medianprops=dict(color=TXT, lw=1.2), whiskerprops=dict(color=TXT, lw=0.6),
                   capprops=dict(color=TXT, lw=0.6), boxprops=dict(edgecolor=TXT, lw=0.6))
    b["boxes"][0].set_facecolor(color); b["boxes"][0].set_alpha(0.25)
    b["boxes"][0].set_zorder(2)


def violin(ax, pos, v, color, width=0.8):
    """Violin (kernel density, cut at the data range) with a box plot inside: median and IQR."""
    p = ax.violinplot([v], positions=[pos], widths=width, showextrema=False, bw_method=0.15)
    for body in p["bodies"]:
        body.set_facecolor(color); body.set_edgecolor(color); body.set_alpha(0.45); body.set_linewidth(0.5)
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    ax.plot([pos, pos], [q1, q3], color=TXT, lw=1.4, solid_capstyle="butt", zorder=3)
    ax.plot([pos], [med], marker="o", ms=2.6, color="white", mec=TXT, mew=0.6, zorder=4)
    return q1, med, q3


# ---------------------------------------------------------------- Experiment I: box + every run
d = load(a.exp1)
d["strat"] = d["label"].str.extract(r"^\w+ ([ABC]) ")[0]
NAMES = {"A": "A default", "B": "B performance", "C": "C reactive"}
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.4))
rng = np.random.default_rng(42)
for ax, prog in zip(axes, ["EP", "CG"]):
    sub = d[d.label.str.startswith(prog + " ")]
    ymax = sub.npb_time_s.max()
    for i, s in enumerate("ABC"):
        v = sub[sub.strat == s].npb_time_s.to_numpy()
        box(ax, i, v, COL[s])
        ax.scatter(i + rng.uniform(-0.22, 0.22, len(v)), v, s=4, color=COL[s], alpha=0.75, lw=0, zorder=5)
        vals, cnt = np.unique(np.round(v, 2), return_counts=True)
        k = cnt.argmax()
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        print(f"Exp I {prog} {s}: n={len(v)} median {med:.3f} IQR {q1:.3f}-{q3:.3f} modal {vals[k]:.2f} x{cnt[k]}")
        if cnt[k] >= 15:
            ax.annotate(f"{cnt[k]}/{len(v)}\n{vals[k]:.2f} s", (i, vals[k]), xytext=(i, v.max() + 0.07 * ymax),
                        ha="center", va="bottom", fontsize=6.5, color=TXT, annotation_clip=False)
    ax.set_ylim(0, ymax * 1.15); ax.set_xlim(-0.55, 2.55)
    ax.set_xticks(range(3)); ax.set_xticklabels(list("ABC"))
    ax.set_title(prog, fontsize=8, pad=3)
    style(ax)
axes[0].set_ylabel("NPB time (s)")
fig.legend(handles=[plt.Line2D([], [], marker="s", ls="", ms=4, color=COL[s], label=NAMES[s]) for s in "ABC"],
           loc="lower center", ncol=3, frameon=False, fontsize=6.5, handletextpad=0.1, columnspacing=0.8,
           borderaxespad=0.1)
fig.tight_layout(pad=0.3, rect=(0, 0.07, 1, 1), w_pad=1.0)
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(a.out, "fig_exp1." + ext), dpi=300)
plt.close(fig)


# ---------------------------------------------------------------- Experiments II and III: violins
def early_late(path):
    """Split a one-hour block by elapsed minutes: early < 25 min, late 30-60 min (same split as the tests)."""
    r = pd.read_csv(path)
    r = r[r.npb_time_s.notna()]
    start = r.wall_s.cumsum() - r.wall_s  # elapsed seconds at the start of each run
    early = r[start < 25 * 60].npb_time_s.to_numpy()
    late = r[(start >= 30 * 60) & (start < 60 * 60)].npb_time_s.to_numpy()
    return early, late


fig, (ax2, ax3) = plt.subplots(1, 2, figsize=(3.4, 2.5), gridspec_kw={"width_ratios": [4, 5]})

# Experiment II: relative to each block's early median, so A (12.1 s) and B (9.5 s) share one axis.
groups = []
for s, path in (("A", a.long_a), ("B", a.long_b)):
    e, l = early_late(path)
    base = np.median(e)
    groups += [(s, "early", e / base), (s, "late", l / base)]
YMAX2 = 1.06
for i, (s, when, v) in enumerate(groups):
    violin(ax2, i, np.clip(v, None, YMAX2), COL[s], width=0.85)
    off = int((v > YMAX2).sum())
    print(f"Exp II {s} {when}: n={len(v)} median {np.median(v):.4f} above axis {off}")
    if off:
        ax2.annotate(f"+{off}↑", (i, YMAX2), ha="center", va="bottom", fontsize=6, color=REF,
                     annotation_clip=False)
ax2.axhline(1.0, color=REF, lw=0.5, ls=":", zorder=1)
ax2.set_ylim(0.985, YMAX2)
ax2.set_xticks(range(4)); ax2.set_xticklabels(["A\nearly", "A\nlate", "B\nearly", "B\nlate"])
ax2.set_ylabel("run time / early median")
ax2.set_title("II: one hour", fontsize=7.5, pad=8)
ax2.text(1.5, -0.2, "<25 vs 30–60 min", transform=ax2.get_xaxis_transform(), ha="center", va="top", fontsize=6.5, color=REF)
style(ax2)

# Experiment III: every run of each block, in seconds. Bimodality = runs with and without the prime core.
h1, h2 = load(a.heat1), load(a.heat2)
blocks = [("B", "1", h1[h1.label.str.contains(" B ")]), ("C", "1", h1[h1.label.str.contains(" C ")]),
          ("G38", "2", h2[h2.label.str.contains("G38")]), ("B", "2", h2[h2.label.str.contains(" B ")]),
          ("G36", "2", h2[h2.label.str.contains("G36")])]
for i, (s, ses, b) in enumerate(blocks):
    v = b.npb_time_s.to_numpy()
    q1, med, q3 = violin(ax3, i, v, COL[s], width=0.85)
    print(f"Exp III {s} s{ses}: n={len(v)} median {med:.2f} IQR {q1:.2f}-{q3:.2f}")
ax3.set_xticks(range(len(blocks)))
ax3.set_xticklabels([f"{s}\ns{ses}" for s, ses, _ in blocks])
ax3.set_ylabel("run time (s)")
ax3.set_ylim(9.3, 11.7)
ax3.set_title("III: heat control", fontsize=7.5, pad=8)
ax3.text(2, -0.2, "session", transform=ax3.get_xaxis_transform(), ha="center", va="top", fontsize=6.5, color=REF)
style(ax3)

fig.tight_layout(pad=0.3, w_pad=1.2)
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(a.out, "fig_dist." + ext), dpi=300)
