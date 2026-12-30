#include "nileforge.h"
int main(void) {
    NF_GPIO_OUT=0x11223344u;
    nf_timer_wait(24u);
    nf_uart_putc('N'); nf_uart_putc('I'); nf_uart_putc('L');
    nf_uart_putc('E'); nf_uart_putc('\n');
    nf_uart_flush();
    NF_SIGNATURE=0x4e494c45u;
    return 0;
}
