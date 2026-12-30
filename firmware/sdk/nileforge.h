/* SPDX-License-Identifier: MIT */
#ifndef NILEFORGE_H
#define NILEFORGE_H
#include <stdint.h>
#define NF_REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define NF_GPIO_OUT NF_REG(0x40000000u)
#define NF_GPIO_IN  NF_REG(0x40000004u)
#define NF_UART_TX  NF_REG(0x40001000u)
#define NF_UART_STATUS NF_REG(0x40001004u)
#define NF_TIMER_COUNT NF_REG(0x40002000u)
#define NF_TIMER_COMPARE NF_REG(0x40002004u)
#define NF_TIMER_CONTROL NF_REG(0x40002008u)
#define NF_TIMER_STATUS NF_REG(0x4000200cu)
#define NF_SIGNATURE NF_REG(0x40003000u)
#define NF_BUS_FAULT NF_REG(0x40003004u)
static inline void nf_uart_putc(uint8_t byte) {
    while (!(NF_UART_STATUS & 1u)) {}
    NF_UART_TX=byte;
}
static inline void nf_uart_flush(void) {
    while (!(NF_UART_STATUS & 1u)) {}
}
static inline void nf_timer_wait(uint32_t ticks) {
    if (!ticks) return;
    NF_TIMER_CONTROL=0;
    NF_TIMER_COUNT=0;
    NF_TIMER_STATUS=1;
    NF_TIMER_COMPARE=ticks;
    NF_TIMER_CONTROL=1;
    while(!(NF_TIMER_STATUS & 1u)) {}
    NF_TIMER_CONTROL=0;
    NF_TIMER_STATUS=1;
}
#endif
