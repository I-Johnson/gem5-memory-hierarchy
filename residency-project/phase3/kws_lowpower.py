# kws_lowpower.py - PD3 gem5 configuration (extends the PD2 configuration) for the low-power
# keyword-spotting processor defined in Project Deliverable 1.
#
# Maps the Phase 1 specification onto gem5 v26 (X86, syscall-emulation):
#   * in-order core            -> X86MinorCPU (closest in-order model)
#   * 16 KB L1I + 16 KB L1D    -> private L1 caches (sizes are arguments)
#   * 256 KB unified L2        -> L2 behind an L2 crossbar
#   * DVFS (200 MHz / 50 MHz)  -> SrcClockDomain with two operating points,
#                                 VoltageDomain with matching voltages,
#                                 registered with an enabled DVFSHandler
#   * clock / power gating     -> CPU power states (ON, CLK_GATED, OFF),
#                                 power_gating_on_idle, and per-state
#                                 MathExprPowerModel equations
#
# Power coefficients below are ILLUSTRATIVE placeholders chosen only to
# exercise gem5's power framework. They are not calibrated to any silicon,
# and every power or energy figure produced is a simulator estimate.
#
# Run (inside the gem5 container, from /gem5):
#   build/X86/gem5.opt -d <outdir> residency_project/d2/kws_lowpower.py \
#       --perf-level 0 --binary residency_project/d2/kws_infer_gem5

import argparse

import m5
from m5.objects import *

p = argparse.ArgumentParser(description="PD3 low-power KWS processor")
p.add_argument("--binary", required=True)
p.add_argument("--frames", type=int, default=4)
p.add_argument("--idle-us", type=int, default=1000)
p.add_argument(
    "--perf-level",
    type=int,
    default=0,
    help="DVFS operating point: 0 = 200 MHz inference, 1 = 50 MHz background",
)
p.add_argument("--cpu", choices=["minor", "timing"], default="minor")
p.add_argument(
    "--issue-width",
    type=int,
    default=1,
    help="MinorCPU decode/issue/commit width (1 = single-issue embedded "
    "core per PD1; gem5's default is 2)",
)
p.add_argument("--l1i", default="16kB")
p.add_argument("--l1d", default="16kB")
p.add_argument("--l2", default="256kB")
p.add_argument(
    "--no-power-gating",
    action="store_true",
    help="keep the idle core clock-gated instead of powering it off",
)
p.add_argument(
    "--dram-powerdown",
    action="store_true",
    help="PD3 optimization: let idle DRAM enter power-down/self-refresh",
)
args = p.parse_args()

# Provisional DVFS table from PD1. Frequencies must be listed in
# descending order; voltages are illustrative and must match one-to-one.
CPU_FREQS = ["200MHz", "50MHz"]
CPU_VOLTS = ["1.0V", "0.75V"]

# Illustrative energy coefficients (see header comment).
EPI_NOM = 20e-12  # J per committed instruction at 1.0 V
E_L1 = 5e-12  # J per L1 access at 1.0 V
E_L2 = 20e-12  # J per L2 access at 1.0 V
P_LEAK_CPU = 50e-6  # W core leakage at 1.0 V
P_LEAK_PER_KB = 0.5e-6  # W SRAM leakage per KB at 1.0 V


class L1ICache(Cache):
    assoc = 2
    tag_latency = data_latency = response_latency = 1
    mshrs = 4
    tgts_per_mshr = 8


class L1DCache(Cache):
    assoc = 4
    tag_latency = data_latency = response_latency = 1
    mshrs = 4
    tgts_per_mshr = 8


class L2Cache(Cache):
    assoc = 8
    tag_latency = data_latency = response_latency = 6
    mshrs = 8
    tgts_per_mshr = 12


def num(x):
    # gem5's MathExpr parser splits on '-' before parsing numbers, so
    # scientific notation such as 2e-11 is misread. Emit plain decimals.
    return f"{x:.15f}".rstrip("0")


def kb(size):
    return int(Addr(size)) // 1024


def state_models(on, gated_static):
    """Power models for ON, CLK_GATED, SRAM_RETENTION, OFF."""
    on_state = MathExprPowerModel(dyn=on[0], st=on[1])
    # Clock gating removes dynamic power but keeps leakage.
    clk_gated = MathExprPowerModel(dyn="0", st=gated_static)
    retention = MathExprPowerModel(dyn="0", st="0")
    off = MathExprPowerModel(dyn="0", st="0")  # power gated: no leakage
    return PowerModel(pm=[on_state, clk_gated, retention, off])


system = System()
system.clk_domain = SrcClockDomain(
    clock="200MHz", voltage_domain=VoltageDomain(voltage="1.0V")
)
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("512MB")]

# Core and caches share one DVFS-controllable domain.
system.cpu_voltage_domain = VoltageDomain(voltage=CPU_VOLTS)
system.cpu_clk_domain = SrcClockDomain(
    clock=CPU_FREQS,
    voltage_domain=system.cpu_voltage_domain,
    domain_id=0,
    init_perf_level=args.perf_level,
)
system.dvfs_handler = DVFSHandler(
    domains=[system.cpu_clk_domain], enable=True, transition_latency="10us"
)

system.cpu = X86MinorCPU() if args.cpu == "minor" else X86TimingSimpleCPU()
system.cpu.clk_domain = system.cpu_clk_domain
if args.cpu == "minor":
    # MinorCPU is Fetch1 -> Fetch2 -> Decode -> Execute: four in-order
    # stages, matching PD1. Narrow it to the requested issue width.
    w = args.issue_width
    system.cpu.decodeInputWidth = w
    system.cpu.executeInputWidth = w
    system.cpu.executeIssueLimit = w
    system.cpu.executeCommitLimit = w
system.cpu.power_gating_on_idle = not args.no_power_gating
system.cpu.pwr_gating_latency = 300  # cycles idle before power-off

system.cpu.icache = L1ICache(size=args.l1i)
system.cpu.dcache = L1DCache(size=args.l1d)
system.cpu.icache_port = system.cpu.icache.cpu_side
system.cpu.dcache_port = system.cpu.dcache.cpu_side

system.l2bus = L2XBar(clk_domain=system.cpu_clk_domain)
system.cpu.icache.mem_side = system.l2bus.cpu_side_ports
system.cpu.dcache.mem_side = system.l2bus.cpu_side_ports
system.l2cache = L2Cache(size=args.l2, clk_domain=system.cpu_clk_domain)
system.l2cache.cpu_side = system.l2bus.mem_side_ports

system.membus = SystemXBar()
system.l2cache.mem_side = system.membus.cpu_side_ports

system.cpu.createInterruptController()
system.cpu.interrupts[0].pio = system.membus.mem_side_ports
system.cpu.interrupts[0].int_requestor = system.membus.cpu_side_ports
system.cpu.interrupts[0].int_responder = system.membus.mem_side_ports
system.system_port = system.membus.cpu_side_ports

system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = LPDDR3_1600_1x32()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.dram.enable_dram_powerdown = args.dram_powerdown
system.mem_ctrl.port = system.membus.mem_side_ports

# --- Power models (gem5 power framework, stat-driven equations) ---------
# Power models look up a SubSystem (for temperature); none of the thermal
# modelling is used, so the 25 C ambient default applies.
system.power_subsystem = SubSystem()
cpu = "system.cpu"  # path() is not valid until Root exists
v2 = "(voltage * voltage)"
leak_cpu = f"{num(P_LEAK_CPU)} * voltage"
system.cpu.power_state.default_state = "ON"
system.cpu.power_model = state_models(
    on=(
        # ON-state power = V^2 * EPI * IPC * f. gem5 weights each state's
        # power by its residency, so this must be the power while ON, not
        # averaged over simSeconds. clock_period is in ticks (1 ps).
        f"{v2} * {num(EPI_NOM)} * {cpu}.ipc * 1000000000000 / clock_period",
        leak_cpu,
    ),
    gated_static=leak_cpu,
)
for name, e_acc in (("icache", E_L1), ("dcache", E_L1)):
    c = getattr(system.cpu, name)
    leak = f"{num(P_LEAK_PER_KB * kb(c.size))} * voltage"
    c.power_state.default_state = "ON"
    c.power_model = state_models(
        on=(
            f"{v2} * {num(e_acc)} * {cpu}.{name}.overallAccesses::total"
            " / simSeconds",
            leak,
        ),
        gated_static=leak,
    )
l2_leak = f"{num(P_LEAK_PER_KB * kb(system.l2cache.size))} * voltage"
system.l2cache.power_state.default_state = "ON"
system.l2cache.power_model = state_models(
    on=(
        f"{v2} * {num(E_L2)} * system.l2cache.overallAccesses::total"
        " / simSeconds",
        l2_leak,
    ),
    gated_static=l2_leak,
)

# --- Workload -----------------------------------------------------------
system.workload = SEWorkload.init_compatible(args.binary)
process = Process()
process.cmd = [args.binary, str(args.frames), str(args.idle_us)]
system.cpu.workload = process
system.cpu.createThreads()

root = Root(full_system=False, system=system)
m5.instantiate()

print(
    f"KWS-LP: cpu={args.cpu} width={args.issue_width} perf_level={args.perf_level} "
    f"({CPU_FREQS[args.perf_level]} @ {CPU_VOLTS[args.perf_level]}) "
    f"L1I={args.l1i} L1D={args.l1d} L2={args.l2} "
    f"power_gating={'on' if not args.no_power_gating else 'off'} "
    f"dram_powerdown={'on' if args.dram_powerdown else 'off'} "
    f"workload={args.binary.split('/')[-1]} arg={args.frames} "
    f"idle_us={args.idle_us}"
)
event = m5.simulate()
print(f"Exiting @ tick {m5.curTick()} because {event.getCause()}")
