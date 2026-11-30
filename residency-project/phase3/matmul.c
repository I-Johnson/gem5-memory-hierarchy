/*
 * matmul.c - compute-bound kernel for PD3.
 * 32x32 int16 matrix multiply into int32 (A, B, C = 2 + 2 + 4 KB), so the
 * working set fits in the 16 KB L1D. Repeated `reps` times.
 * Usage: matmul [reps] [ignored]
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define N 32
static int16_t A[N][N], B[N][N];
static int32_t C[N][N];

int main(int argc, char **argv)
{
    int reps = argc > 1 ? atoi(argv[1]) : 4;
    uint32_t s = 7u;
    for (int i = 0; i < N; i++)
        for (int j = 0; j < N; j++) {
            s = s * 1103515245u + 12345u; A[i][j] = (int16_t)(s >> 20);
            s = s * 1103515245u + 12345u; B[i][j] = (int16_t)(s >> 20);
        }
    uint32_t checksum = 0;
    for (int r = 0; r < reps; r++) {
        for (int i = 0; i < N; i++)
            for (int j = 0; j < N; j++) {
                int32_t acc = r;
                for (int k = 0; k < N; k++)
                    acc += (int32_t)A[i][k] * (int32_t)B[k][j];
                C[i][j] = acc;
            }
        for (int i = 0; i < N; i++)
            for (int j = 0; j < N; j++)
                checksum = checksum * 31u + (uint32_t)C[i][j];
    }
    printf("MATMUL checksum: 0x%08x over %d reps\n", checksum, reps);
    return 0;
}
