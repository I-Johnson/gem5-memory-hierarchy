"""A6 charts from results.csv (real gem5 runs)."""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("results.csv")))
designs = sorted({(int(r["opLat"]), int(r["issueLat"])) for r in rows})
COL = ["#2a78d6", "#eb6834", "#1baf7a"]
MARK = ["o", "s", "^"]
plt.rcParams.update({"font.family": "serif", "font.size": 9})


def get(ol, il, t, k):
    for r in rows:
        if (int(r["opLat"]), int(r["issueLat"]), int(r["threads"])) == (ol, il, t):
            return float(r[k])
    return None


threads = sorted({int(r["threads"]) for r in rows})
fig, axes = plt.subplots(1, 3, figsize=(7.5, 2.6), dpi=200)
for (ol, il), c, m in zip(designs, COL, MARK):
    lab = f"opLat {ol} / issueLat {il}"
    t1 = get(ol, il, 1, "sim_seconds")
    simt = [get(ol, il, t, "sim_seconds") * 1e3 for t in threads]
    sp = [t1 / get(ol, il, t, "sim_seconds") for t in threads]
    ipc = [get(ol, il, t, "ipc_avg") for t in threads]
    axes[0].plot(threads, simt, marker=m, color=c, lw=2, label=lab)
    axes[1].plot(threads, sp, marker=m, color=c, lw=2, label=lab)
    axes[2].plot(threads, ipc, marker=m, color=c, lw=2, label=lab)
axes[1].plot(threads, threads, "--", color="#555", lw=1, label="Ideal")
for ax, yl in zip(axes, ["Simulated time (ms)", "Speedup vs 1 thread",
                         "Avg IPC per core"]):
    ax.set_xlabel("Threads (cores)")
    ax.set_ylabel(yl)
    ax.set_xticks(threads)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#ddd", lw=0.6)
axes[1].legend(frameon=False, fontsize=7)
fig.tight_layout()
fig.savefig("chart_tlp.png")
print("ok")
