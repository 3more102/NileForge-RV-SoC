// SPDX-License-Identifier: MIT
// Generic board adapter: choose actual part, oscillator and pin assignments.
module nileforge_fpga_top #(
    parameter integer CLOCK_HZ=50000000,
    parameter integer BAUD=115200
)(input logic clk_i,rst_btn_ni,
  input logic [7:0] switches_i,
  output logic [7:0] leds_o,
  output logic uart_tx_o,halted_o);
    localparam integer UART_DIV=(CLOCK_HZ+BAUD/2)/BAUD;
    logic [1:0] rst_sync;
    logic [31:0] gpio,sig;
    logic [2:0] reason;
    logic bus_fault;
    // Asynchronous assertion, synchronous release of external reset.
    always_ff @(posedge clk_i or negedge rst_btn_ni)
        if(!rst_btn_ni) rst_sync<=0;
        else rst_sync<={rst_sync[0],1'b1};
    assign leds_o=gpio[7:0];
    nileforge_soc #(.UART_CLKS_PER_BIT(UART_DIV)) soc(
        .clk_i(clk_i),.rst_ni(rst_sync[1]),.gpio_i({24'b0,switches_i}),.gpio_o(gpio),
        .uart_tx_o(uart_tx_o),.halted_o(halted_o),.halt_reason_o(reason),.signature_o(sig),.bus_fault_o(bus_fault));
endmodule
