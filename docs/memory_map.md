# NileForge-RV register map

All addresses are byte addresses. ROM is instruction-only; data SRAM is little-endian.
Software accesses the 32-bit register bases; byte and halfword accesses use the core's
normal lane semantics. A misaligned load/store or target PC halts the core, with no
memory write. MMIO registers are zero-wait and have no read side effects except a
sticky fault on unmapped accesses. SRAM initializes to zero at simulation/power-up;
CPU/peripheral reset does not clear SRAM.

| Base | Extent | Function |
| --- | --- | --- |
| 0x00000000 | 0x1000 | Instruction ROM |
| 0x20000000 | 0x1000 | Data SRAM |
| 0x40000000 | 8 bytes | GPIO output / input |
| 0x40001000 | 8 bytes | UART TX / ready |
| 0x40002000 | 16 bytes | Timer |
| 0x40003000 | 8 bytes | Signature / sticky bus fault |

| Address | Register | Access | Reset | Meaning |
|---|---|---|---|---|
| 0x40000000 | GPIO_OUT | R/W | 0 | Byte-enabled GPIO latch |
| 0x40000004 | GPIO_IN | R | 0 | Two-stage sampled input; stable per-bit switches intended |
| 0x40001000 | UART_TX | W | — | Low-byte strobe sends byte when ready; busy writes ignored; reads zero |
| 0x40001004 | UART_STATUS | R | 1 | Bit 0 ready; other bits zero |
| 0x40002000 | TIMER_COUNT | R/W | 0 | Count increments every enabled clock, wraps modulo 2³² |
| 0x40002004 | TIMER_COMPARE | R/W | 0xffffffff | Sticky event when next increment equals compare |
| 0x40002008 | TIMER_CONTROL | R/W | 0 | Enable bit 0; remaining bits ignored |
| 0x4000200c | TIMER_STATUS | R/W1C | 0 | Pending bit 0; writing one clears it |
| 0x40003000 | SIGNATURE | R/W | 0 | Software-owned test/debug word |
| 0x40003004 | BUS_FAULT | R/W1C | 0 | Sticky bit 0, set on any unmapped data read/write or read-only GPIO/UART write |

UART is TX-only, LSB-first, 8 data bits, one stop bit, no parity; line idle high.
Each bit lasts UART_CLKS_PER_BIT rising clock edges. GPIO/UART status upper bytes read zero
where specified; timer enable/event and bus-fault W1C accept only low-byte writes.
An unmapped read returns zero, unmapped writes have no destination side effect;
BUS_FAULT records the attempted access. This is a diagnostic, **not** a CPU trap.
UART busy writes are legal but ignored. UART TX high-byte writes are ignored.
Timer count writes override increment, compare updates take effect on subsequent
edges, and W1C wins over simultaneous equality. No timer interrupt is implemented.
An out-of-range instruction fetch returns EBREAK. Instruction ROM is not accessible
from the data port.
