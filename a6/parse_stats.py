#!/usr/bin/env python3
# parse_stats.py <m5out_dir> <opLat> <issueLat> <threads>
# Appends one CSV line with the key TLP metrics from stats.txt.
import re
import sys

outdir, oplat, issuelat, threads = sys.argv[1:5]
stats = open(outdir + "/stats.txt", errors="ignore").read()


def grab(pattern):
    return [float(m.group(1)) for m in re.finditer(pattern, stats, re.M)]


sim_seconds = grab(r"^simSeconds\s+(\S+)")
sim_ticks = grab(r"^simTicks\s+(\S+)")
ipcs = grab(r"^system\.cpu\d*\.ipc\s+(\S+)")
cpis = grab(r"^system\.cpu\d*\.cpi\s+(\S+)")
insts = grab(r"^system\.cpu\d*\.commitStats0\.numInsts\s+(\S+)")

# FP + SIMD instruction mix (ops that exercise the FloatSimd FU)
fp_simd = 0.0
for m in re.finditer(
    r"^system\.cpu\d*\.commitStats0\.committedInstType::(\w+)\s+(\d+)",
    stats, re.M,
):
    if m.group(1).startswith(("Float", "Simd")):
        fp_simd += float(m.group(2))

avg = lambda v: (sum(v) / len(v)) if v else 0.0
print(
    "%s,%s,%s,%.6f,%d,%.4f,%.4f,%d,%d"
    % (
        oplat,
        issuelat,
        threads,
        sim_seconds[0] if sim_seconds else 0,
        int(sim_ticks[0]) if sim_ticks else 0,
        avg(ipcs),
        avg(cpis),
        int(fp_simd),
        int(sum(insts)),
    )
)
