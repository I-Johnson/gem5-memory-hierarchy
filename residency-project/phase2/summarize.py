"""Summarize PD2 gem5 runs from m5out/<run>/stats.txt into a table.

Usage: python3 summarize.py [m5out_dir]   (writes results.csv, results.md)
Energy = (sum of each component's residency-weighted dynamic + static
power reported by gem5's power models) x simSeconds. Coefficients in
kws_lowpower.py are illustrative, so energy values are simulator estimates.
"""

import csv
import os
import re
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "m5out"
FRAMES = 4
RUNS = ["minor_200", "minor_50", "minor_200_cg", "minor_50_cg",
        "minor_200_w2", "timing_200", "minor_200_idle20",
        "minor_200_cg_idle20"]
COMPONENTS = ["system.cpu", "system.cpu.icache", "system.cpu.dcache",
              "system.l2cache"]


def load(path):
    stats = {}
    for line in open(path):
        m = re.match(r"^(\S+)\s+([-\d.e+]+|nan|inf)\s", line)
        if m:
            stats[m.group(1)] = float(m.group(2))
    return stats


def checksum(run):
    log = open(os.path.join(OUT, run + ".log")).read()
    m = re.search(r"KWS checksum: (0x[0-9a-f]+)", log)
    return m.group(1) if m else "MISSING"


rows = []
for run in RUNS:
    s = load(os.path.join(OUT, run, "stats.txt"))
    sim_s = s["simSeconds"]
    tick = 1e-12
    res = {st: s.get(f"system.cpu.power_state.pwrStateResidencyTicks::{st}", 0)
           * tick for st in ("ON", "CLK_GATED", "OFF")}
    p_dyn = sum(s[f"{c}.power_model.dynamicPower"] for c in COMPONENTS)
    p_st = sum(s[f"{c}.power_model.staticPower"] for c in COMPONENTS)
    energy = (p_dyn + p_st) * sim_s
    rows.append({
        "run": run,
        "cpu_MHz": round(1e6 / s["system.cpu_clk_domain.clock"]),
        "cpu_V": s["system.cpu_voltage_domain.voltage"],
        "checksum": checksum(run),
        "sim_ms": sim_s * 1e3,
        "insts": int(s["simInsts"]),
        "cycles": int(s["system.cpu.numCycles"]),
        "ipc": s["system.cpu.ipc"],
        "l1i_miss": s["system.cpu.icache.overallMissRate::total"],
        "l1d_miss": s["system.cpu.dcache.overallMissRate::total"],
        "l2_miss": s.get("system.l2cache.overallMissRate::total", 0),
        "on_ms": res["ON"] * 1e3,
        "clkgated_us": res["CLK_GATED"] * 1e6,
        "off_ms": res["OFF"] * 1e3,
        "ms_per_inference": res["ON"] * 1e3 / FRAMES,
        "avg_dyn_mW": p_dyn * 1e3,
        "avg_static_mW": p_st * 1e3,
        "energy_uJ": energy * 1e6,
        "uJ_per_inference": energy * 1e6 / FRAMES,
    })

with open("results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)


def fmt(v):
    return f"{v:.4g}" if isinstance(v, float) else str(v)


with open("results.md", "w") as f:
    keys = list(rows[0])
    f.write("| " + " | ".join(keys) + " |\n")
    f.write("|" + "---|" * len(keys) + "\n")
    for r in rows:
        f.write("| " + " | ".join(fmt(r[k]) for k in keys) + " |\n")
print(open("results.md").read())
