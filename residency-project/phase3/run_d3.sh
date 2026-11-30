#!/bin/bash
# PD3 simulation matrix. Run inside the gem5 container from /gem5:
#   bash residency_project/d3/run_d3.sh
# Configs: B  = PD2 baseline (L2 256 KB, DRAM power-down off)
#          O1 = B + DRAM power-down
#          O2 = O1 + L2 reduced to 64 KB
# Workloads: kws (4 frames, fixed 20 ms frame period), matmul (4 reps),
#            stream (4 passes over 1 MiB).
D=residency_project/d3
GEM5=build/X86/gem5.opt
mkdir -p $D/m5out
run() {  # name, binary, arg, idle_us, extra...
    name=$1; bin=$2; arg=$3; idle=$4; shift 4
    $GEM5 -d $D/m5out/$name $D/kws_lowpower.py --binary $D/$bin \
        --frames $arg --idle-us $idle "$@" > $D/m5out/$name.log 2>&1 &
}
for cfg in B O1 O2; do
    extra=""
    [ $cfg != B ] && extra="--dram-powerdown"
    [ $cfg = O2 ] && extra="$extra --l2 64kB"
    for lvl in 0 1; do
        mhz=$([ $lvl = 0 ] && echo 200 || echo 50)
        # KWS idle fills each 20 ms period after the PD2-measured
        # inference time (4.06 ms at 200 MHz, 16.08 ms at 50 MHz).
        idle=$([ $lvl = 0 ] && echo 15940 || echo 3920)
        run ${cfg}_kws_$mhz    kws_infer_x86 4 $idle --perf-level $lvl $extra
        run ${cfg}_matmul_$mhz matmul_x86    4 0     --perf-level $lvl $extra
        run ${cfg}_stream_$mhz stream_x86    4 0     --perf-level $lvl $extra
    done
done
wait
grep -H "checksum" $D/m5out/*.log
