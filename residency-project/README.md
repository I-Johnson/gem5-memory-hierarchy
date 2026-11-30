# Residency Project: Low-Power Keyword-Spotting Processor in gem5

MSCS-531 (Computer Architecture and Design) residency project: a low-power
in-order processor for always-on, on-device keyword spotting, modelled in
gem5 v26.0.0.0 (X86, syscall-emulation mode).

| Folder | Phase | Contents |
|---|---|---|
| `phase2/` | Implementation (PD2) | gem5 config, KWS workload, preliminary runs |
| `phase3/` | Simulation and optimization (PD3) | 3 workloads x 2 operating points x 3 configurations, parsed results, charts, step transcripts |

## Model

- Core: `X86MinorCPU` (4-stage in-order), single issue
- Caches: 16 KB L1I, 16 KB L1D, 256 KB L2 (64 KB in the PD3 `O2` configuration)
- DVFS: `SrcClockDomain` with 200 MHz @ 1.0 V and 50 MHz @ 0.75 V, `DVFSHandler`
- Gating: core clock-gated then powered off when idle (`power_gating_on_idle`)
- Memory: `LPDDR3_1600_1x32`; PD3 `--dram-powerdown` enables gem5 DRAM power-down / self-refresh
- Power: per-state `MathExprPowerModel` for core and caches with **placeholder
  coefficients** (estimates only); DRAM energy from gem5's built-in DRAMPower model

## How Phase 3 builds on Phase 2

Phase 3 reuses the Phase 2 model rather than replacing it:

- `phase3/kws_lowpower.py` is `phase2/kws_lowpower.py` plus one option,
  `--dram-powerdown` (sets `enable_dram_powerdown` on the LPDDR3 interface).
- `kws_weights.h`, `gen_weights.py` and `m5op_x86.S` are identical; the only
  workload change is that `kws_infer.c` also sleeps after its last frame, so
  every frame is one full 20 ms period.
- The Phase 3 baseline reproduces the Phase 2 result (16.25 ms core-active
  time, IPC 0.333, checksum `0x95e5f18c`).
- Phase 2 left two open issues: DRAM energy was not counted, and the L2
  supplied 83% of idle leakage. Phase 3 adds gem5 DRAM energy, tests DRAM
  power-down (`O1`), and tests a 64 KB L2 (`O2`).
- Phase 3 adds a compute-bound (`matmul.c`) and a memory-bound (`stream.c`)
  workload for comparison.

## Reproduce (PD3)

```bash
docker run --rm -it -v ~/gem5-assignment:/gem5 -w /gem5 \
    ghcr.io/gem5/ubuntu-24.04_all-dependencies:v26-0 bash
apt-get update && apt-get install -y gcc-x86-64-linux-gnu
scons build/X86/gem5.opt -j$(nproc)        # if not already built
# copy residency-project/phase3/ to /gem5/residency_project/d3, then:
cd residency_project/d3
x86_64-linux-gnu-gcc -O2 -static -DGEM5 -o kws_infer_x86 kws_infer.c m5op_x86.S
x86_64-linux-gnu-gcc -O2 -static -o matmul_x86 matmul.c
x86_64-linux-gnu-gcc -O2 -static -o stream_x86 stream.c
cd /gem5 && bash residency_project/d3/run_d3.sh
cd residency_project/d3 && python3 summarize.py && python3 make_charts.py
```

Each workload prints a checksum; every gem5 run matched the native
reference in `native_ref.txt`.

`phase3/screens/` holds the recorded terminal transcripts (`*.txt`, from
`capture.sh`) and the images of them used as report figures.
