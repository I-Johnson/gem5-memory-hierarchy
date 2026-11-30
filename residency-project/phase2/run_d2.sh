#!/bin/bash
# Runs the PD2 preliminary simulation matrix inside the gem5 container.
# Usage (from /gem5): bash residency_project/d2/run_d2.sh
set -e
D=residency_project/d2
GEM5=build/X86/gem5.opt
BIN=$D/kws_infer_gem5
run() {  # name, extra args...
    name=$1; shift
    $GEM5 -d $D/m5out/$name $D/kws_lowpower.py --binary $BIN "$@" \
        > $D/m5out/$name.log 2>&1 &
}
mkdir -p $D/m5out
run minor_200      --perf-level 0
run minor_50       --perf-level 1
run minor_200_cg   --perf-level 0 --no-power-gating
run minor_50_cg    --perf-level 1 --no-power-gating
run minor_200_w2   --perf-level 0 --issue-width 2
run timing_200     --perf-level 0 --cpu timing
run minor_200_idle20    --perf-level 0 --idle-us 20000
run minor_200_cg_idle20 --perf-level 0 --idle-us 20000 --no-power-gating
wait
grep -H "KWS checksum" $D/m5out/*.log
