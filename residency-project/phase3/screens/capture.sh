#!/bin/bash
# Records real terminal transcripts for the report screenshots.
# Run inside the gem5 container from /gem5.
D=residency_project/d3
OUT=$D/screens
P='root@9c69c3bde160:/gem5#'
step() {  # file, commands...
    f=$OUT/$1.txt; shift; : > $f
    for c in "$@"; do
        echo "$P $c" >> $f
        bash -c "$c" >> $f 2>&1
    done
}
step s1_environment "uname -m" "x86_64-linux-gnu-gcc --version | head -1" \
  "ls -la build/X86/gem5.opt" "ls $D"
step s3_compile \
  "cd $D && x86_64-linux-gnu-gcc -O2 -static -DGEM5 -o kws_infer_x86 kws_infer.c m5op_x86.S && x86_64-linux-gnu-gcc -O2 -static -o matmul_x86 matmul.c && x86_64-linux-gnu-gcc -O2 -static -o stream_x86 stream.c && file kws_infer_x86 | cut -c1-90" \
  "cd $D && gcc -O2 -o kws_infer_native kws_infer.c && ./kws_infer_native 4 | tail -1 && gcc -O2 -o matmul_native matmul.c && ./matmul_native 4 && gcc -O2 -o stream_native stream.c && ./stream_native 4"
step s4_single_run \
  "build/X86/gem5.opt -d /tmp/demo $D/kws_lowpower.py --binary $D/kws_infer_x86 --frames 4 --idle-us 15940 --perf-level 0 --dram-powerdown --l2 64kB 2>&1 | grep -v -E '^warn: Base 10|legacy stat|No functional unit|^\$'"
step s5_matrix "time bash $D/run_d3.sh"
step s6_stats \
  "grep -E '^(simSeconds|simInsts)|system.cpu.ipc |cpu.power_state.pwrStateResidencyTicks|l2cache.power_model.(dyn|stat)|rank0.(totalEnergy|averagePower)' $D/m5out/B_kws_200/stats.txt | cut -c1-80" \
  "grep -E 'rank0.(totalEnergy|averagePower|pwrStateTime::(IDLE|SREF|PRE_PDN))' $D/m5out/O1_kws_200/stats.txt | cut -c1-80"
step s7_parse "cd $D && python3 summarize.py | cut -d'|' -f1,3,5,7-10,13"
step s8_charts "cd $D && python3 make_charts.py && ls -la chart*.png"
