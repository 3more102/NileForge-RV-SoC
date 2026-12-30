OUTPUT_ARCH(riscv)
ENTRY(_start)
MEMORY { ROM (rx) : ORIGIN = 0, LENGTH = 4K
         RAM (rw) : ORIGIN = 0x20000000, LENGTH = 4K }
SECTIONS {
    .text : { KEEP(*(.text.start)) *(.text*) } > ROM
    .rodata : { *(.rodata*) *(.srodata*) } > ROM
    .data : { *(.data*) *(.sdata*) } > RAM
    .bss (NOLOAD) : { *(.bss*) *(.sbss*) *(COMMON) } > RAM
    /DISCARD/ : { *(.comment*) *(.eh_frame*) }
}
ASSERT(SIZEOF(.data)==0, "NileForge starter has no initialized data relocation")
ASSERT(SIZEOF(.bss)==0, "NileForge starter example must not rely on BSS initialization")
ASSERT(SIZEOF(.rodata)==0, "NileForge instruction ROM is not mapped on the data port")
