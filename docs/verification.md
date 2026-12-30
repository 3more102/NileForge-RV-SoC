# Verification

The primary native verification command is `make verify`: it regenerates the firmware,
runs Python unit/analytical checks, Icarus RTL benches, and deterministic actual RTL
versus independent Python model differential runs. The latter compile one bench and load
each generated ROM at reset, checking all 32 registers, first 16 SRAM words, PC, cycle
count, halt reason, GPIO output, signature, and fault bit. Seeds are fixed and recorded.
`make waveform` renders an actual VCD containing clock, reset, processor/fabric activity,
UART serial line and timer state. Open with GTKWave if installed.

Evidence (2026-12-30): Icarus 12.0 actual simulation; 17 Python test methods include
300 register ALU, 200 immediate ALU, 150 branch and 200 memory lane cases.
Demo 904 cycles, EBREAK halt, 0x11223344 GPIO, 0x4e494c45 signature, UART "NILE\n"
decoded from serialized pin transitions; fault test checks misalignment, no bus fault
side effect. Direct peripheral bench checks timer reset, compare, W1C, byte strobes,
wrap and UART framing. Differential: 48 random, 4 directed = 52 programs, 6,423 cycles,
2,808 final state values. `evidence/` retains original compiler/run logs, captured VCD,
Python model JSON and per-program differential data. Icarus emits its known conservative
sensitivity-list "constant selects in always_*" messages; simulation still runs and
self-checks. The inherited core is unchanged.

The generic FPGA adapter also elaborated with Icarus (compile only). Native hardware, synthesis, timing closure, physical implementation, ISA compliance
suite, formal proof, interrupts and board constraint validation are **not verified** by these results. Model checks are not physical
measurements. The custom emitter is a firmware generator, not a full text assembler.

## Additional C SDK native verification

The optional GCC path was subsequently exercised using official Debian bare-metal
RISC-V GCC 14.2.0 and binutils 2.44 (RV32I/ILP32, freestanding). `make c-verify
CROSS=riscv64-unknown-elf-` compiles the existing C example and startup/linker SDK
without external libraries, converts the resulting 252-byte raw binary into a
padded instruction image, and runs a distinct native testbench with real serial
pin decoding. The independent model and RTL matched on 1,067 observations:
six state fields, all 32 CPU registers, all 1,024 SRAM words and five serial bytes.
Firmware reached EBREAK at PC 12 after 901 cycles, UART "NILE\n", GPIO
0x11223344, signature 0x4e494c45, restored SP 0x20001000, timer stopped and cleared,
bus fault clear. Compiler-generated instructions include calls, stack operations,
MMIO loads/stores and polling branches.
Original build/native log, binary hashes, ELF attributes, compiled disassembly,
ROM hex, VCD and checker JSON are retained under `evidence/c_sdk_*`.
Only this example and toolchain configuration were verified; it is not a complete
freestanding C runtime, general C compiler compliance suite or hardware result.
