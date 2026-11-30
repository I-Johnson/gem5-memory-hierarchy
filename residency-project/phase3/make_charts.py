"""PD3 charts from results.csv (real gem5 runs)."""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = {r["run"]: r for r in csv.DictReader(open("results.csv"))}
f = lambda run, k: float(R[run][k])
BLUE, ORANGE, INK, GRID = "#2a78d6", "#eb6834", "#222222", "#dddddd"
plt.rcParams.update({"font.family": "serif", "font.size": 9})


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def stacked(ax, labels, onchip, dram, ylabel=None, title=None):
    x = range(len(labels))
    ax.bar(x, onchip, 0.6, color=BLUE, edgecolor="white", label="On-chip")
    ax.bar(x, dram, 0.6, bottom=onchip, color=ORANGE, hatch="///",
           edgecolor="white", label="DRAM")
    for i, (a, b) in enumerate(zip(onchip, dram)):
        ax.text(i, a + b, f"{a + b:.1f}", ha="center", va="bottom",
                fontsize=8, color=INK)
    ax.set_xticks(list(x), labels)
    ax.set_ylim(0, max(a + b for a, b in zip(onchip, dram)) * 1.18)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, fontsize=9)
    style(ax)


# Chart 1: optimization steps at 200 MHz, energy per unit of work.
fig, axes = plt.subplots(1, 3, figsize=(6.5, 2.6), dpi=200)
for ax, (wl, unit) in zip(axes, [("kws", "frame"), ("matmul", "rep"),
                                 ("stream", "pass")]):
    runs = [f"{c}_{wl}_200" for c in ("B", "O1", "O2")]
    stacked(ax, ["B", "O1", "O2"],
            [f(r, "onchip_uJ") / 4 for r in runs],
            [f(r, "dram_uJ") / 4 for r in runs],
            ylabel=f"µJ per {unit}", title=wl.upper() if wl == "kws"
            else wl.capitalize())
axes[0].legend(frameon=False, fontsize=8, loc="upper right")
fig.tight_layout()
fig.savefig("chart1_optimizations.png")

# Chart 2: DVFS policy for KWS at a fixed 20 ms frame period.
fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.5), dpi=200)
for ax, cfg, title in ((axes[0], "B", "Baseline (B)"),
                       (axes[1], "O2", "Optimized (O2)")):
    runs = [f"{cfg}_kws_200", f"{cfg}_kws_50"]
    stacked(ax, ["200 MHz, 1.0 V\nrace to idle", "50 MHz, 0.75 V\nslow"],
            [f(r, "onchip_uJ") / 4 for r in runs],
            [f(r, "dram_uJ") / 4 for r in runs],
            ylabel="µJ per frame", title=title)
axes[0].legend(frameon=False, fontsize=8, loc="lower right")
fig.tight_layout()
fig.savefig("chart2_dvfs_policy.png")

# Chart 3: measured vs theoretical scaling, 50 MHz relative to 200 MHz.
wls = ["kws", "matmul", "stream"]
slow = [f(f"B_{w}_50", "core_active_ms") / f(f"B_{w}_200", "core_active_ms")
        for w in wls]
dyn = [f(f"B_{w}_50", "onchip_dyn_uJ") / f(f"B_{w}_200", "onchip_dyn_uJ")
       for w in wls]
fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.5), dpi=200)
for ax, vals, ideal, ylabel, lab in (
        (axes[0], slow, 4.0, "Active-time ratio (50/200 MHz)",
         "Ideal 4.0× (frequency ratio)"),
        (axes[1], dyn, 0.5625, "Dynamic-energy ratio (50/200 MHz)",
         "Ideal 0.5625 (V² ratio)")):
    ax.bar(range(3), vals, 0.55, color=BLUE, edgecolor="white")
    ax.axhline(ideal, color=INK, linestyle="--", linewidth=1, label=lab)
    for i, v in enumerate(vals):
        ax.text(i, v * 0.5, f"{v:.3g}", ha="center", va="center",
                fontsize=8, color="white")
    ax.set_xticks(range(3), ["KWS", "Matmul", "Stream"])
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, max(max(vals), ideal) * 1.45)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    style(ax)
fig.tight_layout()
fig.savefig("chart3_theory.png")
print("time ratios", [round(v, 3) for v in slow])
print("dyn energy ratios", [round(v, 4) for v in dyn])
print("wrote chart1_optimizations.png chart2_dvfs_policy.png chart3_theory.png")
