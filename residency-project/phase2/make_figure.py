"""Figure 1 for PD2: estimated energy per inference, dynamic vs static."""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = {r["run"]: r for r in csv.DictReader(open("results.csv"))}
bars = [
    ("minor_200", "200 MHz, 1.0 V\n1 ms idle, PG"),
    ("minor_50", "50 MHz, 0.75 V\n1 ms idle, PG"),
    ("minor_200_idle20", "200 MHz, 1.0 V\n20 ms idle, PG"),
    ("minor_200_cg_idle20", "200 MHz, 1.0 V\n20 ms idle, CG only"),
]
dyn, st = [], []
for run, _ in bars:
    r = rows[run]
    ms = float(r["sim_ms"])
    dyn.append(float(r["avg_dyn_mW"]) * ms / 4)  # mW*ms = uJ; 4 frames
    st.append(float(r["avg_static_mW"]) * ms / 4)

plt.rcParams.update({"font.family": "serif", "font.size": 10})
fig, ax = plt.subplots(figsize=(6.5, 3.0), dpi=200)
x = range(len(bars))
ax.bar(x, dyn, width=0.55, color="#2a78d6", label="Dynamic", edgecolor="white",
       linewidth=1)
ax.bar(x, st, width=0.55, bottom=dyn, color="#eb6834", hatch="///",
       label="Static (leakage)", edgecolor="white", linewidth=1)
for i, (d, s) in enumerate(zip(dyn, st)):
    ax.text(i, d + s + 0.15, f"{d + s:.2f}", ha="center", va="bottom",
            fontsize=9, color="#222")
ax.set_xticks(list(x), [b[1] for b in bars], fontsize=8.5)
ax.set_ylabel("Energy per inference (µJ)")
ax.set_ylim(0, max(d + s for d, s in zip(dyn, st)) * 1.15)
ax.spines[["top", "right"]].set_visible(False)
ax.yaxis.grid(True, color="#ddd", linewidth=0.6)
ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper left", fontsize=9)
fig.tight_layout()
fig.savefig("figure1_energy.png")
for (run, _), d, s in zip(bars, dyn, st):
    print(f"{run}: dyn {d:.3f} uJ, static {s:.3f} uJ, total {d + s:.3f}")
