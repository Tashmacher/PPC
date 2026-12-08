import argparse, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COL = {"A": "#f47230", "B": "#257de0", "C": "#00b894"}
TXT, GRID = "#191919", "#e6e6e6"
NAMES = {"A": "A default", "B": "B performance", "C": "C heat-aware"}
MIN_TIE = 15  # annotate modal value when at least this many runs share it

ap = argparse.ArgumentParser()
ap.add_argument("csv"); ap.add_argument("--out", default=".")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
d = pd.read_csv(a.csv)
d["verified"] = d["verified"].astype(str).str.lower() == "true"
if (~d.verified).any():
    print("WARNING unverified runs:\n", d[~d.verified].groupby("label").size())
else:
    print("All %d runs verified." % len(d))
d["strat"] = d["label"].str.extract(r"^\w+ ([ABC]) ")[0]
d = d[d.verified]

plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans", "text.color": TXT,
    "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT, "axes.edgecolor": TXT,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5, "pdf.fonttype": 42})
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.4))
rng = np.random.default_rng(42)
for ax, prog in zip(axes, ["EP", "CG"]):
    sub = d[d.program.str.upper().str.startswith(prog.lower().upper())] if False else d[d.label.str.startswith(prog + " ")]
    ymax = sub.npb_time_s.max(); ymin = sub.npb_time_s.min()
    for i, s in enumerate("ABC"):
        v = sub[sub.strat == s].npb_time_s.to_numpy()
        # deterministic jitter, spread ties horizontally by rank within equal values
        x = i + rng.uniform(-0.28, 0.28, len(v))
        ax.scatter(x, v, s=5, color=COL[s], alpha=0.6, lw=0, zorder=5)
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        ax.plot([i, i], [q1, q3], color=TXT, lw=0.8, zorder=2, solid_capstyle="butt")
        ax.plot([i - 0.36, i + 0.36], [med, med], color=TXT, lw=1.2, zorder=3, solid_capstyle="butt")
        vals, cnt = np.unique(np.round(v, 2), return_counts=True)
        k = cnt.argmax()
        print(f"{prog} {s}: n={len(v)} modal {vals[k]:.2f} x{cnt[k]} median {med} IQR {q1}-{q3}")
        if cnt[k] >= MIN_TIE:
            ax.annotate(f"{cnt[k]}/{len(v)}\n{vals[k]:.2f} s", (i, vals[k]), xytext=(i, v.max() + 0.07 * ymax),
                        textcoords="data", ha="center", va="bottom", fontsize=7,
                        color=TXT, annotation_clip=False)
    pad = (ymax - ymin) * 0.28
    ax.set_ylim(0, ymax + (ymax - ymin) * 0.45 if False else ymax * 1.15)
    ax.set_xlim(-0.55, 2.55)
    ax.set_xticks(range(3)); ax.set_xticklabels(list("ABC"))
    for t, s in zip(ax.get_xticklabels(), "ABC"): t.set_color(TXT)
    ax.set_title(prog, fontsize=8, pad=3, color=TXT)
    ax.yaxis.grid(True, color=GRID, lw=0.5, zorder=0); ax.set_axisbelow(True)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
axes[0].set_ylabel("NPB time (s)")
axes[0].set_ylim(0, axes[0].get_ylim()[1])
fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", ms=3.5, color=COL[s], label=NAMES[s]) for s in "ABC"],
           loc="lower center", ncol=3, frameon=False, fontsize=6.5, handletextpad=0.1, columnspacing=0.8,
           borderaxespad=0.1)
fig.tight_layout(pad=0.3, rect=(0, 0.07, 1, 1), w_pad=1.0)
for ext in ("pdf", "png"):
    fig.savefig(os.path.join(a.out, "fig_exp1." + ext), dpi=300)
