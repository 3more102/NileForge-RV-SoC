# NileForge-RV SoC

**An original open educational RISC-V microcontroller platform with reproducible RTL and firmware verification.**

NileForge integrates the publicly licensed OpenRV32 single-cycle RV32I-*subset* core
with new memory-mapped peripherals, ROM/RAM, a firmware SDK, reference model,
self-checking RTL benches, deterministic differential tests and a generic FPGA starter.
The project organization is inspired by MCU SoC platforms such as Wujian100 Open;
it contains no Wujian100 source and does not claim equivalent functionality, mature
IP, commercial readiness, or silicon performance.

![NileForge architecture](docs/architecture.svg)

## Native results

| Evidence | Verified result |
|---|---|
| Python tests | 17 methods passed, including 850 deterministic analytical cases |
| RTL integrated demo | 904 cycles, EBREAK, signature `0x4e494c45` |
| GPIO / UART / timer | GPIO `0x11223344`; real decoded 8N1 UART `NILE\n`; timer compare/W1C |
| Fault handling | Misaligned load halts without bus side effect; mapped/unmapped diagnostic |
| Direct peripheral bench | Timer reset, masks, wrap, compare, W1C; UART frame timing |
| RTL/model differential | 52 programs, 6,423 cycles, 2,808 matched final state values |
| Waveform | [Native VCD](evidence/demo.vcd) · [rendered actual trace](evidence/demo_waveform.svg) |

See [actual RTL logs](evidence/rtl_tests.txt), [differential log](evidence/differential.txt),
[per-run JSON](evidence/differential.json), and [verification scope](docs/verification.md).
No hardware board or physical-design result is claimed.

## Quick start

Requires Python 3.9+, make, and Icarus Verilog for native RTL checks. No external
Python packages, proprietary simulator or cross-compiler required for the primary demo.

```sh
sudo apt-get install python3 make iverilog
make test          # independent Python model and deterministic ROM
make model         # print expected demo result
make rtl-test      # upstream-compatible Icarus SV compile and native self-checks
make differential  # deterministic actual RTL/model test series
make verify        # tests + RTL + differential, any failure exits nonzero
make waveform      # build/demo.vcd
```

Optional C firmware starter: with an installed bare-metal RV32 GCC/objcopy toolchain,
`make c-demo CROSS=riscv32-unknown-elf-` generates `build/hello.hex`. Use that image
by overriding the SoC ROM_INIT parameter in a separate bench/top. This optional
cross-compiled path has not been executed in the recorded environment. The generated
default firmware is toolchain-independent and fully exercised by the native bench.
C starter avoids initialized data, BSS and read-only data objects because instruction ROM is not data-mapped; linker assertions enforce that limitation.

## Memory map

- 4 KiB instruction ROM at `0x00000000` (Harvard instruction only)
- 4 KiB SRAM at `0x20000000` (little-endian, byte-enable stores)
- GPIO at `0x40000000` (output latch and two-stage synchronized inputs)
- UART TX at `0x40001000` (8N1, ready polling)
- Timer at `0x40002000` (count, compare, enable, W1C event)
- Test signature and sticky bus fault at `0x40003000`

See the [full register map](docs/memory_map.md). Polling MMIO only. A bus fault records
an invalid data address without taking an architectural trap. SRAM resets are
documented; out-of-range instruction fetch returns EBREAK.

## Repository layout

```text
rtl/core/                 Original OpenRV32 core (source unchanged)
rtl/peripherals/          UART TX and timer RTL
rtl/nileforge_soc.sv      ROM/RAM, address decode, GPIO, system registers
firmware/sdk/             Validated machine-code emitter, C MMIO header, linker/startup
firmware/examples/        Deterministic firmware and optional hello.c
firmware/images/          Checked-in generated ROM images
model/soc.py              Independent RV32I-subset execution/MMIO model
tb/                       Integrated, peripheral and differential SV testbenches
tests/                    Independent model and tool regression tests
tools/                    Binary-to-ROM and real RTL differential runner
fpga/                     Generic FPGA top, clock/pin template, Vivado synthesis starter
docs/                     Architecture diagram, memory map and verification scope
evidence/                 Native logs, VCD, model/differential results
.github/workflows/        Reproducible CI definition
```

## Supported and unsupported operations

Implemented inherited RV32I-style integer ALU and immediate operations, all six
conditional branches, LUI/AUIPC, JAL/JALR, byte/halfword/word loads and stores,
FENCE as a no-op, EBREAK/ECALL as diagnostic halts. Illegal encodings/misaligned
data and control flow have documented nonarchitectural halt reasons. No CSRs,
architectural exceptions, privilege, interrupts, compressed/M/A extensions,
cache, bus wait states, UART RX, DMA, clock-domain crossing for general data,
or memory protection. Not an RV32I compliance-certified CPU or safety-critical MCU.

FPGA starter `fpga/nileforge_fpga_top.sv` uses a reset release synchronizer and
integer baud divisor. Select a real device, oscillator and pin map before attempting
board use. ROM/RAM have asynchronous reads, which may infer LUTs rather than block
RAM. The generic top elaborated successfully with Icarus; synthesis and timing reports not generated here.

## Attribution and license

The core in `rtl/core/rv32_core.sv` is an unchanged copy of the user's public MIT
[OpenRV-Cores](https://github.com/3more102/OpenRV-Cores/tree/766dbab6fb59599f725757c5c4a830aa73f5c81a)
(core commit `766dbab6fb59599f725757c5c4a830aa73f5c81a`). Original attribution and MIT
license retained. All new NileForge components are licensed under MIT; see [LICENSE](LICENSE).
NileForge is not affiliated with XuanTie or OpenHW.
