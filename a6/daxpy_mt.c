/*
 * daxpy_mt.c - Multi-threaded DAXPY kernel for MSCS 531 Assignment 6
 *
 * DAXPY: y = a * x + y   (double-precision scaled vector addition)
 *
 * Each of T worker threads owns a contiguous slice of the x and y
 * vectors and applies the DAXPY update to its slice REPS times.
 * The main thread creates T-1 workers with pthread_create() and
 * computes slice 0 itself, then joins all workers (pthread_join()).
 *
 * Build (static, for gem5 syscall-emulation mode):
 *   x86_64-linux-gnu-gcc -static -O3 -pthread daxpy_mt.c -o daxpy_mt
 *
 * Run (native, for a quick sanity check):
 *   ./daxpy_mt <threads> <n_elems> <reps>
 *   ./daxpy_mt 4 200000 10
 */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double  a;          /* scalar multiplier                */
static double *x, *y;      /* input / in-out vectors           */
static long    n;          /* total number of elements         */
static int     reps;       /* repetitions to amplify the work  */

typedef struct {
    long start;            /* first element this thread owns   */
    long end;              /* one past the last element        */
} slice_t;

static void *daxpy_worker(void *arg)
{
    slice_t *s = (slice_t *)arg;
    for (int r = 0; r < reps; r++)
        for (long i = s->start; i < s->end; i++)
            y[i] = a * x[i] + y[i];
    return NULL;
}

int main(int argc, char **argv)
{
    int nthreads = (argc > 1) ? atoi(argv[1]) : 1;
    n            = (argc > 2) ? atol(argv[2]) : 200000;
    reps         = (argc > 3) ? atoi(argv[3]) : 10;

    a = 2.0;
    x = malloc((size_t)n * sizeof(double));
    y = malloc((size_t)n * sizeof(double));
    if (!x || !y) { fprintf(stderr, "malloc failed\n"); return 1; }
    for (long i = 0; i < n; i++) { x[i] = (double)i; y[i] = (double)(n - i); }

    pthread_t *tid = malloc((size_t)nthreads * sizeof(pthread_t));
    slice_t   *sl  = malloc((size_t)nthreads * sizeof(slice_t));
    long chunk = n / nthreads;

    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);

    /* Spawn T-1 workers; main thread takes slice 0. */
    for (int t = 1; t < nthreads; t++) {
        sl[t].start = t * chunk;
        sl[t].end   = (t == nthreads - 1) ? n : (t + 1) * chunk;
        pthread_create(&tid[t], NULL, daxpy_worker, &sl[t]);
    }
    sl[0].start = 0; sl[0].end = chunk;
    daxpy_worker(&sl[0]);

    for (int t = 1; t < nthreads; t++)
        pthread_join(tid[t], NULL);

    clock_gettime(CLOCK_MONOTONIC, &t1);

    /* Consume the result so the compiler cannot delete the loops. */
    double checksum = 0.0;
    for (long i = 0; i < n; i++) checksum += y[i];

    double secs = (double)(t1.tv_sec - t0.tv_sec)
                + (double)(t1.tv_nsec - t0.tv_nsec) / 1e9;
    printf("daxpy_mt: threads=%d n=%ld reps=%d checksum=%.1f wall=%.3fs\n",
           nthreads, n, reps, checksum, secs);
    return 0;
}
