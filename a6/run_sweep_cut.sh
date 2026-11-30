#!/bin/bash
# Reduced A6 sweep (deadline): designs 1/6, 3/4, 6/1 x threads 1, 2, 4,
# N=200000, REPS=2 (README default is 10). Runs in parallel.
set -e
cd /gem5
echo "=== [1/4] cross-compiler: $(x86_64-linux-gnu-gcc --version | head -1)"
echo "=== [2/4] build daxpy_mt (static, -O3)"
x86_64-linux-gnu-gcc -static -O3 -pthread a6/daxpy_mt.c -o a6/daxpy_mt
echo "--- FloatSimd-op check:"
objdump -d a6/daxpy_mt | grep -m4 -E 'mulpd|addpd|mulsd|addsd' || true
echo "=== [3/4] Hello World sanity run"
build/X86/gem5.opt --outdir=m5out/a6_hello configs/learning_gem5/part1/simple.py 2>&1 | tail -3
echo "=== [4/4] sweep"
N=200000; R=2
for OL in 1 3 6; do IL=$((7 - OL)); for T in 1 2 4; do
  OUT=m5out/a6_o${OL}_i${IL}_t${T}
  ( build/X86/gem5.opt --outdir=$OUT a6/tlp_daxpy.py --cmd=/gem5/a6/daxpy_mt \
      --options="$T $N $R" --num-cpus=$T --oplat=$OL --issuelat=$IL > $OUT.log 2>&1;
    echo "--- done opLat=$OL issueLat=$IL threads=$T: $(grep -E 'daxpy_mt:|Exiting' $OUT.log | tr '\n' ' ')" ) &
done; done
wait
echo "opLat,issueLat,threads,sim_seconds,sim_ticks,ipc_avg,cpi_avg,floatsimd_insts,total_insts" > a6/results.csv
for OL in 1 3 6; do IL=$((7 - OL)); for T in 1 2 4; do
  python3 a6/parse_stats.py m5out/a6_o${OL}_i${IL}_t${T} $OL $IL $T >> a6/results.csv
done; done
echo "=== SWEEP DONE"; cat a6/results.csv
