/* Minimal gem5 m5op for x86 SE mode (encoding from
 * include/gem5/asm/generic/m5ops.h and util/m5/src/abi/x86/m5op.S). */
.macro m5op_func, name, func
        .globl \name
\name:
        .byte 0x0F, 0x04
        .word \func
        ret
.endm
.text
m5op_func m5_quiesce_ns, 0x02
.section .note.GNU-stack,"",@progbits
