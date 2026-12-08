"""Experiment runner: runs NPB benchmarks on the phone under chosen core placements.

Runs on the laptop and drives the phone over adb. For every run it:
  1. waits until the phone has cooled down (skin and SoC temperature thresholds);
  2. records temperatures, battery and screen state before the run;
  3. starts the benchmark with the configuration's cores (taskset), thread count
     (OMP_NUM_THREADS) and optional thread pinning (OMP_PROC_BIND/OMP_PLACES);
  4. samples cluster clocks and temperatures every ~0.5 s while it runs, and, for
     configurations with a thermal controller, moves the program's threads to other
     cores when a temperature threshold is crossed (approach C2);
     for configurations with a predictive guard (runner/guard.py), decides before each
     run of a sustained block whether it starts without the prime core;
  5. parses NPB's own "Time in seconds" and "Verification" lines, and optionally the
     hardware counters from simpleperf;
  6. appends one row to raw.csv (and the samples to samples.csv).

All (configuration, repetition) pairs run in one random order fixed by the plan's seed,
so slow drift (battery, room temperature) is spread over all configurations.

Usage:
  python run.py plans/smoke.json --out ../results/smoke
  python run.py plans/profile.json --out ../results/profile --dry-run
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import datetime as dt
import hashlib
import json
import platform
import random
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from guard import PredictiveGuard

ADB = r"C:\Users\nb30979\android-platform-tools\platform-tools\adb.exe"
PHONE_DIR = "/data/local/tmp/npb/bin"
STUDY = Path(__file__).resolve().parent.parent
LOCAL_BIN = STUDY / "build" / "bin"

# Named core sets on this phone (see PLATFORM.md). Bit i = CPU i.
PLACEMENTS = {
    "default": None,       # no taskset: Android's scheduler decides (approach A)
    "little": "07",        # CPUs 0-2, Cortex-A520
    "mid": "78",           # CPUs 3-6, Cortex-A720 2.6 GHz
    "prime": "80",         # CPU 7,   Cortex-A720 2.9 GHz
    "midprime": "f8",      # CPUs 3-7
    "all": "ff",           # CPUs 0-7
    "little1": "01", "mid1": "08",
}
POLICIES = {"little": 0, "mid": 3, "prime": 7}
SENSORS = ("AP", "SKIN", "BATTERY")
GUARD_KEYS = ("engaged", "T_now", "slope_c_per_min", "T_proj", "reason")
COUNTER_EVENTS = ["cpu-cycles:u", "instructions:u", "raw-stall-backend-mem:u", "cache-misses:u"]


# --------------------------------------------------------------------------- phone access
class PhoneShell:
    """One persistent `adb shell`, so each command costs no adb start-up time."""

    def __init__(self) -> None:
        self.p = subprocess.Popen([ADB, "shell"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                  errors="replace", bufsize=1)
        self.lock = threading.Lock()
        self.n = 0

    def run(self, cmd: str) -> str:
        with self.lock:
            self.n += 1
            marker = f"__END_{self.n}__"
            self.p.stdin.write(f"{cmd}\necho {marker}\n")
            self.p.stdin.flush()
            out = []
            for line in self.p.stdout:
                if line.strip() == marker:
                    return "".join(out)
                out.append(line)
            raise RuntimeError("adb shell closed (phone disconnected?)")

    def close(self) -> None:
        try:
            self.p.stdin.write("exit\n")
            self.p.stdin.flush()
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


def parse_thermal(text: str) -> dict:
    """Live values from the 'Current temperatures from HAL' section only.

    The 'Cached temperatures' section printed before it is not refreshed during a run.
    """
    temps, status, in_hal = {}, None, False
    for line in text.splitlines():
        if line.startswith("Thermal Status:"):
            status = int(line.split(":")[1])
        if line.startswith("Current temperatures from HAL"):
            in_hal = True
            continue
        if in_hal:
            if not line.startswith("\t"):
                break
            m = re.search(r"mValue=([-\d.]+), mType=\d+, mName=(\w+),", line)
            if m and m.group(2) in SENSORS:
                temps[m.group(2)] = float(m.group(1))
    return {"status": status, **temps}


def read_state(sh: PhoneShell) -> dict:
    """Temperatures, thermal status and the current clock of each cluster (MHz)."""
    freq_cmd = "; ".join(f"cat /sys/devices/system/cpu/cpufreq/policy{p}/scaling_cur_freq"
                         for p in POLICIES.values())
    out = sh.run(f"date +%s%N; {freq_cmd}; dumpsys thermalservice")
    lines = out.splitlines()
    state = {"phone_ns": int(lines[0])}
    for i, name in enumerate(POLICIES):
        state[f"mhz_{name}"] = int(lines[1 + i]) // 1000
    state.update(parse_thermal("\n".join(lines[1 + len(POLICIES):])))
    return state


def battery_and_screen(sh: PhoneShell) -> dict:
    b = sh.run("dumpsys battery")
    w = re.search(r"mWakefulness=(\w+)", sh.run("dumpsys power 2>/dev/null | grep -m1 mWakefulness="))

    def field(name):
        m = re.search(rf"^\s*{name}: (.+)$", b, re.M)
        return m.group(1).strip() if m else ""
    return {"battery_level": field("level"), "battery_status": field("status"),
            "usb_powered": field("USB powered"), "ac_powered": field("AC powered"),
            "battery_temp_c": int(field("temperature") or 0) / 10,
            "wakefulness": w.group(1) if w else ""}


# --------------------------------------------------------------------------- one run
def build_command(cfg: dict) -> str:
    env = {"OMP_NUM_THREADS": str(cfg["threads"])}
    if cfg.get("bind"):
        env.update(OMP_PROC_BIND="true", OMP_PLACES="threads")  # "cores" is wrong on this phone (see PLATFORM.md)
    env.update(cfg.get("env", {}))
    mask = cfg.get("mask") or PLACEMENTS[cfg["placement"]]
    parts = ["env", *[f"{k}={v}" for k, v in env.items()]]
    if mask:
        parts += ["taskset", mask]
    if cfg.get("counters"):
        parts += ["simpleperf", "stat", "-e", ",".join(COUNTER_EVENTS)]
    parts.append(f"./{cfg['program']}")
    return f"cd {PHONE_DIR} && " + " ".join(parts) + " 2>&1"


def move_threads(sh: PhoneShell, program: str, mask: str) -> int:
    """Re-pin every thread of the running program (toybox taskset has no -a)."""
    out = sh.run(f"pid=$(pidof {program}); [ -n \"$pid\" ] && for t in /proc/$pid/task/*; do "
                 f"taskset -p {mask} ${{t##*/}} >/dev/null 2>&1 && echo ok; done")
    return out.count("ok")


def parse_npb(out: str) -> dict:
    def grab(label):
        m = re.search(rf"{label}\s*=\s*(\S+)", out)
        return m.group(1) if m else ""
    res = {"npb_time_s": grab("Time in seconds"), "npb_mops": grab("Mop/s total"),
           "verified": grab("Verification") == "SUCCESSFUL"}
    for ev in COUNTER_EVENTS:
        m = re.search(rf"^\s*([\d,]+)\s+{re.escape(ev)}", out, re.M)
        res[ev.split(":")[0]] = m.group(1).replace(",", "") if m else ""
    return res


def cooldown(sh: PhoneShell, cd: dict) -> tuple[float, dict]:
    t0 = time.time()
    time.sleep(cd.get("min_wait_s", 5))
    while True:
        s = read_state(sh)
        if (s.get("SKIN", 99) <= cd["skin_max"] and s.get("AP", 99) <= cd["ap_max"]) \
                or time.time() - t0 > cd["max_wait_s"]:
            return time.time() - t0, s
        time.sleep(2)


def run_one(sh: PhoneShell, cfg: dict, plan: dict, run_id: int,
            cool: bool = True, guard: PredictiveGuard | None = None) -> tuple[dict, list[dict]]:
    if cool:
        waited, before = cooldown(sh, plan["cooldown"])
    else:  # sustained mode: next run starts immediately, heat accumulates
        waited, before = 0.0, read_state(sh)
    gdec = {}
    if guard is not None:
        if cool:  # a new block starts: forget the previous block's history
            guard.reset()
        if guard.sensor in before:
            guard.observe(before["phone_ns"] / 1e9, before[guard.sensor])
        gdec = guard.decide()
        if gdec["engaged"]:  # placed once at launch, never migrated mid-run
            cfg = {**cfg, "mask": guard.hot_mask}
    bat = battery_and_screen(sh)
    samples, events = [], []
    done = threading.Event()
    phase = ["run"]  # "run" while the benchmark runs, "post" during the window after it
    ctl = cfg.get("controller")
    normal_mask = cfg.get("mask") or PLACEMENTS[cfg["placement"]] or "ff"
    moved = False

    def sampler():
        nonlocal moved
        t_start = time.time()
        next_tick = t_start
        while not done.is_set():
            next_tick += plan["sample_interval_s"]
            try:
                s = read_state(sh)
            except Exception:
                break
            s["t_s"] = round(time.time() - t_start, 3)
            s["phase"] = phase[0]
            s["event"] = ""
            if guard is not None and guard.sensor in s:
                guard.observe(s["phone_ns"] / 1e9, s[guard.sensor])
            if ctl and phase[0] == "run":  # thermal controller with hysteresis (approach C2)
                v = s.get(ctl["sensor"], 0)
                if not moved and v >= ctl["hot"]:
                    n = move_threads(sh, cfg["program"], ctl["hot_mask"])
                    moved, s["event"] = True, f"move->{ctl['hot_mask']} ({n} threads)"
                elif moved and v <= ctl["cool"]:
                    n = move_threads(sh, cfg["program"], normal_mask)
                    moved, s["event"] = False, f"move->{normal_mask} ({n} threads)"
                if s["event"]:
                    events.append(f"{s['t_s']}s {s['event']}")
            samples.append(s)
            done.wait(max(0.0, next_tick - time.time()))

    th = threading.Thread(target=sampler, daemon=True)
    t0 = time.time()
    proc = subprocess.Popen([ADB, "shell", build_command(cfg)], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    th.start()
    try:
        out, _ = proc.communicate(timeout=plan.get("max_runtime_s", 900))
    except subprocess.TimeoutExpired:
        proc.kill()
        sh.run(f"pkill -f {cfg['program']}")
        out = "TIMEOUT"
    wall = time.time() - t0
    # The thermal service refreshes only every ~8-10 s, so keep sampling after the run
    # until a refresh that reflects the run has certainly happened.
    phase[0] = "post"
    time.sleep(plan.get("post_window_s", 12))
    done.set()
    th.join(timeout=10)
    after = read_state(sh)
    run_s = [s for s in samples if s["phase"] == "run"]

    row = {"run_id": run_id, "label": cfg["label"], "program": cfg["program"],
           "placement": cfg.get("placement", ""),
           "mask": (cfg.get("mask") or normal_mask) if cfg.get("placement") != "default" else "",
           "threads": cfg["threads"], "bind": bool(cfg.get("bind")),
           "env": json.dumps(cfg.get("env", {})), "controller": json.dumps(ctl) if ctl else "",
           **parse_npb(out), "wall_s": round(wall, 3), "cooldown_wait_s": round(waited, 1),
           **{f"before_{k}": before.get(k) for k in SENSORS},
           **{f"after_{k}": after.get(k) for k in SENSORS},
           **{f"max_{k}": max((s.get(k, 0) for s in samples), default="") for k in SENSORS},
           "max_thermal_status": max((s.get("status") or 0 for s in samples), default=""),
           **{f"mean_mhz_{c}": round(sum(s[f"mhz_{c}"] for s in run_s) / len(run_s))
              if run_s else "" for c in POLICIES},
           **{f"min_mhz_{c}": min((s[f"mhz_{c}"] for s in run_s), default="") for c in POLICIES},
           "n_samples": len(run_s), "controller_events": " | ".join(events),
           **{f"guard_{k}": gdec.get(k, "") for k in GUARD_KEYS}, **bat}
    if not row["verified"]:
        row["error_output"] = out[-500:].replace("\n", " ")
    for s in samples:
        s["run_id"] = run_id
    return row, samples


# --------------------------------------------------------------------------- environment
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def environment(sh: PhoneShell, plan: dict) -> dict:
    g = lambda c: sh.run(c).strip()
    ndk_props = Path(r"C:\Users\nb30979\android-ndk\android-ndk-r30\source.properties")
    npb_git = STUDY / "vendor" / "NPB-CPP"
    try:
        npb_commit = subprocess.run(["git", "-C", str(npb_git), "rev-parse", "HEAD"],
                                    capture_output=True, text=True).stdout.strip()
    except Exception:
        npb_commit = ""
    programs = sorted({c["program"] for c in plan["configs"]})
    return {
        "started": dt.datetime.now().isoformat(timespec="seconds"),
        "phone_fingerprint": g("getprop ro.build.fingerprint"),
        "phone_model": g("getprop ro.product.model"),
        "kernel": g("uname -r"),
        "governors": {n: g(f"cat /sys/devices/system/cpu/cpufreq/policy{p}/scaling_governor")
                      for n, p in POLICIES.items()},
        "cpu_capacity": g("cat /sys/devices/system/cpu/cpu*/cpu_capacity").split(),
        "idle_state": read_state(sh),
        **battery_and_screen(sh),
        "npb_commit": npb_commit,
        "ndk": ndk_props.read_text().strip() if ndk_props.exists() else "",
        "binaries_sha256_local": {p: sha256(LOCAL_BIN / p) for p in programs if (LOCAL_BIN / p).exists()},
        "binaries_sha256_phone": {p: g(f"sha256sum {PHONE_DIR}/{p}").split()[0] for p in programs},
        "laptop": platform.platform(), "python": sys.version.split()[0],
        "plan": plan,
    }


def keep_laptop_awake(on: bool) -> None:
    if sys.platform == "win32":
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))


# --------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dry-run", action="store_true", help="print the run order and commands only")
    a = ap.parse_args()
    plan = json.loads(a.plan.read_text(encoding="utf-8"))

    sustained = plan.get("order") == "sustained"
    if sustained:
        # Test 2: configurations in a seeded random order; each one's runs back-to-back
        # with no cooldown in between (heat accumulates); full cooldown before each block.
        cfg_order = list(range(len(plan["configs"])))
        random.Random(plan["seed"]).shuffle(cfg_order)
        order = [(ci, r) for ci in cfg_order for r in range(plan["repetitions"])]
    else:
        # Test 1: every (configuration, repetition) in one shuffled order, cooldown before each.
        order = [(ci, r) for ci in range(len(plan["configs"])) for r in range(plan["repetitions"])]
        random.Random(plan["seed"]).shuffle(order)
    if a.dry_run:
        for i, (ci, r) in enumerate(order):
            c = plan["configs"][ci]
            cool = "cool" if (not sustained or r == 0) else "    "
            print(f"{i:3d} rep{r} {cool} {c['label']:<28} {build_command(c)}")
        print(f"{len(order)} runs")
        return

    a.out.mkdir(parents=True, exist_ok=False)  # never overwrite earlier data
    sh = PhoneShell()
    keep_laptop_awake(True)
    try:
        env = environment(sh, plan)
        if env["binaries_sha256_local"] != env["binaries_sha256_phone"]:
            sys.exit("binaries on the phone differ from build/bin: push them again")
        if env["wakefulness"] != "Awake":
            print(f"note: phone screen state is {env['wakefulness']} (recorded per run)")
        (a.out / "env.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
        raw_f = open(a.out / "raw.csv", "w", newline="", encoding="utf-8")
        smp_f = open(a.out / "samples.csv", "w", newline="", encoding="utf-8")
        raw_w = smp_w = None
        guards = {ci: PredictiveGuard(c["guard"]) for ci, c in enumerate(plan["configs"]) if c.get("guard")}
        if guards and not sustained:
            sys.exit("the predictive guard needs order 'sustained' (it learns within a block)")
        for i, (ci, rep) in enumerate(order):
            cfg = plan["configs"][ci]
            row, samples = run_one(sh, cfg, plan, i, cool=(not sustained or rep == 0),
                                   guard=guards.get(ci))
            row = {"order": i, "rep": rep, **row}
            if raw_w is None:
                raw_w = csv.DictWriter(raw_f, fieldnames=list(row) + ["error_output"])
                raw_w.writeheader()
            raw_w.writerow(row)
            raw_f.flush()
            for s in samples:
                if smp_w is None:
                    smp_w = csv.DictWriter(smp_f, fieldnames=list(s), extrasaction="ignore")
                    smp_w.writeheader()
                smp_w.writerow(s)
            smp_f.flush()
            ok = "ok " if row["verified"] else "FAIL"
            print(f"[{i + 1}/{len(order)}] {ok} {cfg['label']:<28} {row['npb_time_s']:>7} s  "
                  f"skin {row['before_SKIN']}->{row['after_SKIN']}  waited {row['cooldown_wait_s']} s"
                  + (f"  {row['controller_events']}" if row["controller_events"] else "")
                  + (f"  guard {row['guard_reason']} proj {row['guard_T_proj']}"
                     f"{' ENGAGED' if row['guard_engaged'] else ''}" if row["guard_reason"] else ""),
                  flush=True)
        raw_f.close()
        smp_f.close()
        env["finished"] = dt.datetime.now().isoformat(timespec="seconds")
        (a.out / "env.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
        print("done")
    finally:
        keep_laptop_awake(False)
        sh.close()


if __name__ == "__main__":
    main()
