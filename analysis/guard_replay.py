"""Offline check of the predictive thermal guard on recorded sustained blocks.

Replays the skin-temperature samples of a recorded block through runner/guard.py,
deciding before each run exactly as the runner would, and reports when (if ever) the
guard would have taken the prime core.

The "scaled" scenarios multiply the recorded rise above the start temperature by a
factor, to imitate hotter situations in which the skin does reach the limit. They are
synthetic: they test the timing of the guard, not the phone. "lead" is the time between
the guard engaging and the skin reaching the limit; FALSE marks an engagement although
the skin never reaches the limit. Blocks of a reactive controller (C) are replayed only
up to the run where that controller first acted.

Usage:
  python guard_replay.py ../results/test3-long-2026-12-07 ../results/test2-sustained-2026-12-07
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "runner"))
from guard import PredictiveGuard  # noqa: E402


def replay(samples: pd.DataFrame, runs: pd.DataFrame, cfg: dict, scale: float = 1.0) -> pd.DataFrame:
    g = PredictiveGuard(cfg)
    t0 = samples["phone_ns"].iloc[0]
    T_start = samples["SKIN"].iloc[0]
    out = []
    for _, r in runs.iterrows():
        d = g.decide()
        out.append({"rep": r["rep"], "t_min": round(((samples.loc[samples.run_id == r.run_id, "phone_ns"].min()
                                                      - t0) / 6e10), 2), **d})
        for _, s in samples[samples.run_id == r.run_id].iterrows():
            T = T_start + (s["SKIN"] - T_start) * scale
            g.observe((s["phone_ns"] - t0) / 1e9, T)
    return pd.DataFrame(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path, nargs="+")
    ap.add_argument("--scale", type=float, nargs="+", default=[1.0, 1.1, 1.15, 1.25])
    ap.add_argument("--limit", type=float, default=38.0, help="skin C (Android LIGHT is 40; vendor trimming ~37-38)")
    ap.add_argument("--horizon", type=float, default=180)
    ap.add_argument("--window", type=float, default=300)
    ap.add_argument("--warmup", type=float, default=180)
    ap.add_argument("--model", default="exp", choices=["exp", "linear"])
    a = ap.parse_args()
    cfg = {"limit": a.limit, "horizon_s": a.horizon, "window_s": a.window,
           "warmup_s": a.warmup, "model": a.model}
    print(f"limit {a.limit} C, model {a.model}, horizon {a.horizon:.0f} s, "
          f"window {a.window:.0f} s, warm-up {a.warmup:.0f} s")
    print(f"{'block':<44}{'scale':>6}{'reaches limit':>15}{'guard engages':>15}{'lead':>10}")
    for d in a.results:
        raw = pd.read_csv(d / "raw.csv")
        smp = pd.read_csv(d / "samples.csv")
        for label, runs in raw.groupby("label", sort=False):
            if runs["controller"].notna().any() and (runs["controller_events"].notna()).any():
                # replay only the runs before the reactive controller first acted
                first = runs.index[runs["controller_events"].notna()][0]
                runs = runs.loc[:first - 1]
            s = smp[smp.run_id.isin(runs.run_id)].sort_values("phone_ns")
            if len(runs) < 5:
                continue
            for scale in a.scale:
                res = replay(s, runs, cfg, scale)
                T0 = s["SKIN"].iloc[0]
                Ts = T0 + (s["SKIN"] - T0) * scale
                cross = s.loc[Ts >= a.limit, "phone_ns"]
                c_min = (cross.iloc[0] - s["phone_ns"].iloc[0]) / 6e10 if len(cross) else None
                eng = res[res.engaged]
                e_min = eng.iloc[0].t_min if len(eng) else None
                end_min = (s["phone_ns"].iloc[-1] - s["phone_ns"].iloc[0]) / 6e10
                check = 2 * a.horizon / 60   # the guard claims "limit within one horizon"
                if e_min is None:
                    lead = "  -  "
                elif c_min is not None and c_min - e_min <= check:
                    lead = f"{c_min - e_min:5.1f}"
                elif c_min is not None:
                    lead = f"EARLY {c_min - e_min:.1f}"
                elif end_min - e_min >= check:
                    lead = "FALSE"
                else:
                    lead = "n/a"   # block ended before the claim could be checked
                name = f"{d.name[:22]} {label}"
                print(f"{name:<44}{scale:>6}{(f'{c_min:.1f} min' if c_min else 'never'):>15}"
                      f"{(f'{e_min:.1f} min' if e_min is not None else 'never'):>15}{lead:>10}")


if __name__ == "__main__":
    main()
