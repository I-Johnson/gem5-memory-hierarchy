"""Parse PD3 gem5 runs (m5out/<cfg>_<workload>_<MHz>/stats.txt).

Writes results.csv. Energy sources:
  * on-chip (core + L1s + L2): gem5 MathExprPowerModel output, i.e.
    residency-weighted dynamic + static power x simSeconds. Coefficients
    are PLACEHOLDERS (see kws_lowpower.py), so these are estimates.
  * DRAM: gem5's built-in DRAMPower model (rank*.totalEnergy), using the
    LPDDR3_1600_1x32 datasheet currents shipped with gem5.
"""
import csv
import glob
import os
import re

COMPONENTS = ["system.cpu", "system.cpu.icache", "system.cpu.dcache",
              "system.l2cache"]
WORK = {"kws": "frame", "matmul": "rep", "stream": "pass"}
UNITS = 4  # frames / reps / passes per run


def load(path):
    s = {}
    for line in open(path):
        m = re.match(r"^(\S+)\s+([-\d.e+]+)\s", line)
        if m:
            s[m.group(1)] = float(m.group(2))
    return s


def checksum(run):
    m = re.search(r"checksum: (0x[0-9a-f]+)", open(f"m5out/{run}.log").read())
    return m.group(1) if m else "MISSING"


rows = []
for d in sorted(glob.glob("m5out/*/stats.txt")):
    run = d.split("/")[1]
    cfg, wl, mhz = run.split("_")
    s = load(d)
    t = s["simSeconds"]
    p_onchip = sum(s[f"{c}.power_model.dynamicPower"]
                   + s[f"{c}.power_model.staticPower"] for c in COMPONENTS)
    p_dyn = sum(s[f"{c}.power_model.dynamicPower"] for c in COMPONENTS)
    e_on = p_onchip * t * 1e6  # uJ
    e_dyn = p_dyn * t * 1e6
    e_dram = sum(v for k, v in s.items()
                 if re.match(r"system\.mem_ctrl\.dram\.rank\d+\.totalEnergy$",
                             k)) * 1e-6  # pJ -> uJ
    ins = s["simInsts"]
    on_ticks = s["system.cpu.power_state.pwrStateResidencyTicks::ON"]
    st = lambda k: s.get(f"system.mem_ctrl.dram.rank0.pwrStateTime::{k}", 0)
    dram_total = sum(st(k) for k in ("IDLE", "REF", "SREF", "PRE_PDN",
                                     "ACT", "ACT_PDN"))
    rows.append({
        "run": run, "config": cfg, "workload": wl, "MHz": int(mhz),
        "checksum": checksum(run),
        "sim_ms": t * 1e3,
        "core_active_ms": on_ticks * 1e-9,
        "insts": int(ins),
        "cycles": int(s["system.cpu.numCycles"]),
        "ipc": s["system.cpu.ipc"],
        "cpi": s["system.cpu.cpi"],
        "l1d_miss": s["system.cpu.dcache.overallMissRate::total"],
        "l2_miss": s.get("system.l2cache.overallMissRate::total", 0),
        "onchip_dyn_uJ": e_dyn,
        "onchip_uJ": e_on,
        "dram_uJ": e_dram,
        "total_uJ": e_on + e_dram,
        "onchip_pJ_per_inst": e_on * 1e6 / ins,
        "total_pJ_per_inst": (e_on + e_dram) * 1e6 / ins,
        "total_uJ_per_unit": (e_on + e_dram) / UNITS,
        "avg_power_mW": (e_on + e_dram) / (t * 1e3),
        "edp_uJ_ms": (e_on + e_dram) * t * 1e3,
        "dram_lowpower_frac": (st("SREF") + st("PRE_PDN") + st("ACT_PDN"))
        / dram_total if dram_total else 0,
    })

order = {"B": 0, "O1": 1, "O2": 2}
rows.sort(key=lambda r: (order[r["config"]], r["workload"], -r["MHz"]))
with open("results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
cols = ["run", "checksum", "sim_ms", "core_active_ms", "ipc", "l2_miss",
        "onchip_uJ", "dram_uJ", "total_uJ", "total_pJ_per_inst",
        "total_uJ_per_unit", "avg_power_mW", "dram_lowpower_frac"]
print(" | ".join(cols))
for r in rows:
    print(" | ".join(f"{r[c]:.4g}" if isinstance(r[c], float) else str(r[c])
                     for c in cols))
