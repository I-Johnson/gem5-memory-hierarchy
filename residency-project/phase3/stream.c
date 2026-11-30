/*
 * stream.c - memory-bound kernel for PD3.
 * Writes then reads a 1 MiB int32 array (4x the 256 KB L2), touching one
 * word per 64-byte cache line on each read pass so nearly every access
 * misses to DRAM. Usage: stream [passes] [ignored]
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define WORDS (1u << 18) /* 1 MiB of int32 */
#define STRIDE 16u       /* 16 x 4 B = one 64 B line */
static int32_t buf[WORDS];

int main(int argc, char **argv)
{
    int passes = argc > 1 ? atoi(argv[1]) : 4;
    for (uint32_t i = 0; i < WORDS; i += STRIDE)
        buf[i] = (int32_t)(i * 2654435761u);
    uint32_t checksum = 0;
    for (int p = 0; p < passes; p++)
        for (uint32_t i = 0; i < WORDS; i += STRIDE)
            checksum = checksum * 31u + (uint32_t)buf[i] + (uint32_t)p;
    printf("STREAM checksum: 0x%08x over %d passes\n", checksum, passes);
    return 0;
}
