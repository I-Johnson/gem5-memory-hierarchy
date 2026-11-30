# tlp_daxpy.py - gem5 SE-mode config for MSCS 531 Assignment 6 (TLP)
#
# Simulates a shared-memory multicore: N in-order MinorCPUs, private
# 32 KiB L1 I/D caches, a shared 256 KiB L2, DDR3 memory.
# The FloatSimd functional unit's opLat / issueLat are set from the
# command line so the design space (opLat + issueLat = 7) can be swept
# WITHOUT rebuilding gem5 (the FU pool is a Python config object).
#
# Usage:
#   build/X86/gem5.opt --outdir=m5out/o1_i6_t4 \
#       /gem5/a6/tlp_daxpy.py --cmd=/gem5/a6/daxpy_mt \
#       --options="4 200000 10" --num-cpus=4 --oplat=1 --issuelat=6

import argparse

import m5
from m5.objects import (
    AddrRange,
    Cache,
    DDR3_1600_8x8,
    L2XBar,
    MemCtrl,
    X86MinorCPU,
    MinorDefaultFloatSimdFU,
    MinorDefaultIntDivFU,
    MinorDefaultIntFU,
    MinorDefaultIntMulFU,
    MinorDefaultMemFU,
    MinorDefaultMiscFU,
    MinorDefaultPredFU,
    MinorFUPool,
    Process,
    Root,
    SEWorkload,
    SrcClockDomain,
    System,
    SystemXBar,
    VoltageDomain,
)

parser = argparse.ArgumentParser()
parser.add_argument("--cmd", required=True, help="path to daxpy_mt binary")
parser.add_argument("--options", default="", help="args: threads n reps")
parser.add_argument("--num-cpus", type=int, default=1)
parser.add_argument("--oplat", type=int, default=6)
parser.add_argument("--issuelat", type=int, default=1)
args = parser.parse_args()


def make_fu_pool(oplat, issuelat):
    """Fresh FU pool per CPU, identical to MinorDefaultFUPool except the
    FloatSimd FU takes opLat / issueLat from the command line."""
    return MinorFUPool(
        funcUnits=[
            MinorDefaultIntFU(),
            MinorDefaultIntFU(),
            MinorDefaultIntMulFU(),
            MinorDefaultIntDivFU(),
            MinorDefaultFloatSimdFU(opLat=oplat, issueLat=issuelat),
            MinorDefaultPredFU(),
            MinorDefaultMemFU(),
            MinorDefaultMiscFU(),
        ]
    )


class L1Cache(Cache):
    size = "32KiB"
    assoc = 8
    tag_latency = 1
    data_latency = 1
    response_latency = 1
    mshrs = 16
    tgts_per_mshr = 8


class L2Cache(Cache):
    size = "256KiB"
    assoc = 8
    tag_latency = 10
    data_latency = 10
    response_latency = 10
    mshrs = 32
    tgts_per_mshr = 16


system = System()
system.clk_domain = SrcClockDomain(
    clock="1GHz", voltage_domain=VoltageDomain()
)
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("2GiB")]

system.membus = SystemXBar()
system.l2bus = L2XBar()

system.l2 = L2Cache()
system.l2.cpu_side = system.l2bus.mem_side_ports
system.l2.mem_side = system.membus.cpu_side_ports

system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = DDR3_1600_8x8()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.port = system.membus.mem_side_ports

system.system_port = system.membus.cpu_side_ports

# gem5 v26: the x86 in-order CPU class is X86MinorCPU (MinorCPU is a module)
system.cpu = [X86MinorCPU(cpu_id=i) for i in range(args.num_cpus)]
for cpu in system.cpu:
    cpu.fuPool = make_fu_pool(args.oplat, args.issuelat)
    cpu.clk_domain = system.clk_domain
    cpu.createInterruptController()
    # x86 needs its local APIC wired to the memory bus
    cpu.interrupts[0].pio = system.membus.mem_side_ports
    cpu.interrupts[0].int_requestor = system.membus.cpu_side_ports
    cpu.interrupts[0].int_responder = system.membus.mem_side_ports

    cpu.icache = L1Cache()
    cpu.dcache = L1Cache()
    cpu.icache_port = cpu.icache.cpu_side
    cpu.dcache_port = cpu.dcache.cpu_side
    cpu.icache.mem_side = system.l2bus.cpu_side_ports
    cpu.dcache.mem_side = system.l2bus.cpu_side_ports

# Multi-threaded SE workload: ONE process, one thread context per CPU.
# pthread_create() in daxpy_mt maps new threads onto the free contexts.
system.workload = SEWorkload.init_compatible(args.cmd)
process = Process()
process.cmd = [args.cmd] + args.options.split()
system.multi_thread = True
for cpu in system.cpu:
    cpu.workload = process
    cpu.createThreads()

root = Root(full_system=False, system=system)
m5.instantiate()

print(
    "A6 config: cpus=%d opLat=%d issueLat=%d cmd=%s %s"
    % (args.num_cpus, args.oplat, args.issuelat, args.cmd, args.options)
)
exit_event = m5.simulate()
print("Exiting @ tick %i because %s" % (m5.curTick(), exit_event.getCause()))
