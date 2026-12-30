.section .text.start,"ax",@progbits
.globl _start
_start:
    lui sp, 0x20001
    # C examples are deliberately freestanding and use no initialized globals.
    call main
    ebreak
1:  j 1b
