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
suite, formal proof, interrupts, board constraint validation and optional cross-compiled
C example execution are **not verified** by these results. Model checks are not physical
measurements. The custom emitter is a firmware generator, not a full text assembler.
The C example requires a freestanding RV32I-capable GCC toolchain; it is a starter
workflow, not a demonstrated compiled binary in the current tool environment.
