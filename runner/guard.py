"""Predictive thermal guard (the "next step" from Test 3).

Test 3 showed the weakness of a fixed-threshold controller: it took the prime core away at
36 C although the skin was levelling off below 38 C, giving up about 20 % speed for nothing.
(Android's first throttling level on this phone is LIGHT at 40 C; the phone's own frequency
control starts trimming clocks at about 37-38 C, see PLATFORM.md.) The guard acts on where the temperature is *going*, not where it is.

Why a short horizon and not the final (steady-state) temperature: replaying Test 3 offline
(analysis/guard_replay.py) showed that the steady state cannot be estimated early. Heating
has a fast (~1 min, chip) and a slow (~10 min, case) time constant; a one-exponential fit
underestimates it during the first ten minutes, a fixed-tau fit overestimates it and gives
false alarms, and even the full 20 minutes only pin it to about 37-38 C. A forecast a few
minutes ahead, from the recent trend, is reliable.

Rule, evaluated before each run of a sustained block:
  * wait `warmup_s` so the fast chip transient is over (a line through it overshoots);
  * fit the last `window_s` seconds of the sensor, by default with a small exponential
    (captures the slowing of the rise; "linear" is the simpler alternative);
  * project it `horizon_s` ahead;
  * engage (the next run starts without the prime core) when the projection reaches
    `limit - margin` on `confirm` consecutive decisions, or at once when the current value
    is within `emergency` of the limit;
  * once engaged, release when the value has dropped `release_drop` below the limit.

The decision is made at run start, so threads are placed once and never migrated mid-run
(no lost cache contents, unlike the reactive controller of Tests 2 and 3).
"""
from __future__ import annotations

import math


def exp_projection(ts: list[float], temps: list[float], ahead_s: float) -> tuple[float, float]:
    """Fit T = a - b*exp(-(t - t_last)/tau) (tau on a log grid) and project ahead_s past the
    last point. Captures the slowing of the rise, unlike a straight line.
    Returns (projected value, slope per second at the last point)."""
    n, t_last = len(ts), ts[-1]
    best = None
    tau = 30.0
    while tau <= 7200.0:
        xs = [math.exp(-(t - t_last) / tau) for t in ts]   # 1 at the last point
        mx, my = sum(xs) / n, sum(temps) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx > 1e-12:
            c = sum((x - mx) * (y - my) for x, y in zip(xs, temps)) / sxx   # c = -b
            a = my - c * mx
            sse = sum((a + c * x - y) ** 2 for x, y in zip(xs, temps))
            if best is None or sse < best[0]:
                best = (sse, a, c, tau)
        tau *= 1.03
    if best is None:
        return temps[-1], 0.0
    _, a, c, tau = best
    return a + c * math.exp(-ahead_s / tau), -c / tau


def linear_trend(ts: list[float], temps: list[float]) -> tuple[float, float]:
    """Least-squares line through the points: (value at the last t, slope per second)."""
    n = len(ts)
    mt, my = sum(ts) / n, sum(temps) / n
    stt = sum((t - mt) ** 2 for t in ts)
    slope = sum((t - mt) * (y - my) for t, y in zip(ts, temps)) / stt if stt > 0 else 0.0
    return my + slope * (ts[-1] - mt), slope


class PredictiveGuard:
    def __init__(self, cfg: dict) -> None:
        self.sensor = cfg.get("sensor", "SKIN")
        self.limit = cfg.get("limit", 38.0)          # skin C to stay below (vendor clock trimming ~37-38)
        self.horizon_s = cfg.get("horizon_s", 180)   # how far ahead to project
        self.window_s = cfg.get("window_s", 300)     # how much recent history to fit
        self.model = cfg.get("model", "exp")         # "exp" (curved) or "linear" projection
        self.warmup_s = cfg.get("warmup_s", 180)     # skip the fast chip transient (~1 min tau)
        self.margin = cfg.get("margin", 0.2)
        self.emergency = cfg.get("emergency", 0.5)
        self.release_drop = cfg.get("release_drop", 2.0)
        self.confirm = cfg.get("confirm", 2)
        self.hot_mask = cfg.get("hot_mask", "7f")
        self.reset()

    def reset(self) -> None:
        self.ts: list[float] = []
        self.temps: list[float] = []
        self.engaged = False
        self.streak = 0

    def observe(self, t_block_s: float, temp: float) -> None:
        self.ts.append(t_block_s)
        self.temps.append(temp)

    def decide(self) -> dict:
        """Call before each run. Returns the decision and the numbers behind it."""
        info = {"engaged": self.engaged, "T_now": self.temps[-1] if self.temps else None,
                "slope_c_per_min": None, "T_proj": None, "reason": ""}
        if not self.temps:
            info["reason"] = "no data"
            return info
        now = self.temps[-1]
        if self.engaged:
            if now <= self.limit - self.release_drop:
                self.engaged, self.streak = False, 0
                info["reason"] = "release"
            else:
                info["reason"] = "hold"
            info["engaged"] = self.engaged
            return info
        if now >= self.limit - self.emergency:
            self.engaged = True
            info.update(engaged=True, reason="emergency")
            return info
        if self.ts[-1] - self.ts[0] < self.warmup_s:
            info["reason"] = "warm-up"
            return info
        cut = max(self.ts[-1] - self.window_s, self.ts[0] + self.warmup_s / 2)
        i = next(k for k, t in enumerate(self.ts) if t >= cut)
        if self.model == "linear":
            level, slope = linear_trend(self.ts[i:], self.temps[i:])
            proj = level + slope * self.horizon_s
        else:
            proj, slope = exp_projection(self.ts[i:], self.temps[i:], self.horizon_s)
        info.update(slope_c_per_min=round(slope * 60, 3), T_proj=round(proj, 2))
        if proj >= self.limit - self.margin:
            self.streak += 1
            if self.streak >= self.confirm:
                self.engaged = True
                info.update(engaged=True, reason="predicted")
                return info
            info["reason"] = f"predicted hot {self.streak}/{self.confirm}"
        else:
            self.streak = 0
            info["reason"] = "predicted ok"
        return info
