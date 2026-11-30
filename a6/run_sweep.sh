#!/bin/bash
# run_sweep.sh - MSCS 531 Assignment 6 TLP sweep.
# Run INSIDE the gem5 Docker container with the repo mounted at /gem5:
#   docker run --rm -it -v ~/gem5-assignment:/gem5 -w /gem5 \
#     ghcr.io/gem5/ubuntu-24.04_all-dependencies:v26-0 bash
#   bash a6/run_sweep.sh 2>&1 | tee a6/sweep_log.txt
set -e
cd /gem5

echo "=== [1/4] cross-compiler"
if ! command -v x86_64-linux-gnu-gcc >/dev/null 2>&1; then
  apt-get update -qq && apt-get install -y -qq gcc-x86-64-linux-gnu
fi

echo "=== [2/4] build daxpy_mt (static, -O3 vectorizes to packed-double SSE)"
x86_64-linux-gnu-gcc -static -O3 -pthread a6/daxpy_mt.c -o a6/daxpy_mt
echo "--- FloatSimd-op check (expect mulpd/addpd or mulsd/addsd):"
objdump -d a6/daxpy_mt | grep -m4 -E 'mulpd|addpd|mulsd|addsd' || true

echo "=== [3/4] Hello World sanity run (rubric requirement)"
build/X86/gem5.opt --outdir=m5out/a6_hello \
  configs/learning_gem5/part1/simple.py | tail -3

echo "=== [4/4] FloatSimdFU opLat/issueLat sweep x thread counts"
N=200000
R=10
echo "opLat,issueLat,threads,sim_seconds,sim_ticks,ipc_avg,cpi_avg,floatsimd_insts,total_insts" > a6/results.csv
for OL in 1 2 3 4 5 6; do
  IL=$((7 - OL))
  for T in 1 2 4 8; do
    OUT=m5out/a6_o${OL}_i${IL}_t${T}
    echo "--- run: opLat=$OL issueLat=$IL threads=$T"
    build/X86/gem5.opt --outdir=$OUT a6/tlp_daxpy.py \
      --cmd=/gem5/a6/daxpy_mt --options="$T $N $R" \
      --num-cpus=$T --oplat=$OL --issuelat=$IL | tail -2
    python3 a6/parse_stats.py $OUT $OL $IL $T >> a6/results.csv
  done
done

echo "=== SWEEP DONE"
cat a6/results.csv
