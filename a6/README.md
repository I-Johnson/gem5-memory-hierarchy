# MSCS 531 Assignment 6 - Part 2 run package (gem5 TLP / MinorCPU FloatSimdFU)

Everything runs in your existing gem5 setup. No gem5 rebuild needed -
the FloatSimdFU opLat/issueLat values are Python config parameters.

## Steps (about 30-60 min total, mostly unattended)

1. Copy the `a6` folder from this package into `~/gem5-assignment/`
   (your gem5 repo folder on the Mac). It will appear inside the
   container as `/gem5/a6/`.

2. Start the container:

   docker run --rm -it -v ~/gem5-assignment:/gem5 -w /gem5 \
     ghcr.io/gem5/ubuntu-24.04_all-dependencies:v26-0 bash

3. Inside the container, run the whole sweep with one command:

   bash a6/run_sweep.sh 2>&1 | tee a6/sweep_log.txt

   It will:
   - install the x86 cross-compiler if the container is fresh
   - build a6/daxpy_mt (static x86 binary, -O3, pthreads)
   - show a vectorization check (mulpd/addpd lines = FloatSimd ops)
   - run the Hello World sanity check the rubric asks for
   - run 24 simulations: opLat/issueLat in {1/6, 2/5, 3/4, 4/3, 5/2, 6/1}
     x threads in {1, 2, 4, 8}, saving m5out/a6_o*_i*_t*/ stats
   - collect everything into a6/results.csv

4. When it finishes, send back (any of these):
   - drag the `a6` results (results.csv + sweep_log.txt) into the same
     Google Drive folder this package came from, or
   - push to GitHub (see below), or
   - text screenshots of the final `cat a6/results.csv` output.

I will then build the graphs, figures, and the final report PDF.

## GitHub (required by the assignment)

Repo: https://github.com/I-Johnson/gem5-memory-hierarchy (the existing
MSCS 531 class repo; A3 files at root, A4 under a4/). A6 goes in a new
folder `a6/` - same per-assignment folder pattern. After the sweep:

  git clone https://github.com/I-Johnson/gem5-memory-hierarchy.git
  cp -r ~/gem5-assignment/a6 gem5-memory-hierarchy/
  mkdir -p gem5-memory-hierarchy/a6/m5out_summary
  cp -r ~/gem5-assignment/m5out/a6_* gem5-memory-hierarchy/a6/m5out_summary/ 2>/dev/null
  cd gem5-memory-hierarchy && git add a6 && \
    git commit -m "Add Assignment 6: TLP FloatSimdFU opLat/issueLat sweep" && git push

## Notes / troubleshooting

- Docker Desktop memory should stay at 24 GB (your earlier setting).
- If `build/X86/gem5.opt` is missing, the repo was re-cloned; rebuild is
  NOT part of this script - tell me and I'll walk you through it.
- If a run looks stuck, it's just simulating; each config takes roughly
  1-3 minutes. The tee'd log shows progress per run.
- To change problem size: edit N and R at the top of run_sweep.sh
  (defaults 200000 elements x 10 reps).

## Files

- daxpy_mt.c    - annotated multi-threaded DAXPY kernel (pthreads)
- tlp_daxpy.py  - gem5 SE-mode config: N MinorCPUs, L1s + shared L2,
                  DDR3, FloatSimdFU opLat/issueLat from the command line
- run_sweep.sh  - compile + sanity check + 24-run sweep + CSV
- parse_stats.py- pulls simSeconds, IPC, CPI, FP/SIMD insts from stats.txt
