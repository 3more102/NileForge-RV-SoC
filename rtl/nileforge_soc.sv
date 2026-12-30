// SPDX-License-Identifier: MIT
// NileForge-RV educational MCU: OpenRV32 core, Harvard ROM, data RAM and MMIO.
module nileforge_soc #(
    parameter ROM_WORDS=1024, RAM_WORDS=1024,
    parameter ROM_INIT="firmware/images/demo.hex",
    parameter UART_CLKS_PER_BIT=16
)(
    input logic clk_i,rst_ni,
    input logic [31:0] gpio_i,
    output logic [31:0] gpio_o,
    output logic uart_tx_o, halted_o,
    output logic [2:0] halt_reason_o,
    output logic [31:0] signature_o,
    output logic bus_fault_o
);
    localparam [31:0] RAM_BASE=32'h20000000;
    localparam [31:0] GPIO_BASE=32'h40000000;
    localparam [31:0] UART_BASE=32'h40001000;
    localparam [31:0] TIMER_BASE=32'h40002000;
    localparam [31:0] SYS_BASE=32'h40003000;
    logic [31:0] rom [0:ROM_WORDS-1], ram [0:RAM_WORDS-1];
    logic [31:0] ia,id,da,dw,dr,timer_read;
    logic dv,we,uart_ready,ram_sel,gpio_sel,uart_sel,timer_sel,sys_sel,access_ok;
    logic [3:0] ws;
    logic [31:0] gpio_sync1,gpio_sync2;
    integer i,j;
    // Deterministic FPGA power-up / simulation initialization; soft reset
    // does not erase SRAM. ROM image is a fixed build-time parameter.
    initial begin
        for(i=0;i<ROM_WORDS;i=i+1) rom[i]=32'h00100073;
        for(i=0;i<RAM_WORDS;i=i+1) ram[i]=0;
        $readmemh(ROM_INIT,rom);
    end
    assign id=(ia<ROM_WORDS*4 && ia[1:0]==0)?rom[ia>>2]:32'h00100073;
    assign ram_sel=(da>=RAM_BASE && da-RAM_BASE<RAM_WORDS*4);
    assign gpio_sel=(da>=GPIO_BASE && da-GPIO_BASE<8);
    assign uart_sel=(da>=UART_BASE && da-UART_BASE<8);
    assign timer_sel=(da>=TIMER_BASE && da-TIMER_BASE<16);
    assign sys_sel=(da>=SYS_BASE && da-SYS_BASE<8);
    // Zero read and sticky bus fault for unmapped or read-only writes.
    // No architectural access-fault trap in inherited zero-wait core.
    assign access_ok=ram_sel || timer_sel ||
                     (gpio_sel && (!we || !da[2])) ||
                     (uart_sel && (!we || !da[2])) || sys_sel;
    assign dr=ram_sel?ram[(da-RAM_BASE)>>2]:
              gpio_sel?(da[2]?gpio_sync2:gpio_o):
              uart_sel?(da[2]?{31'b0,uart_ready}:32'b0):
              timer_sel?timer_read:
              sys_sel?(da[2]?{31'b0,bus_fault_o}:signature_o):32'b0;
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if(!rst_ni) begin gpio_o<=0; gpio_sync1<=0;gpio_sync2<=0; signature_o<=0;bus_fault_o<=0; end
        else begin
            gpio_sync1<=gpio_i; gpio_sync2<=gpio_sync1;
            if(dv) begin
                if(!access_ok) bus_fault_o<=1;
                if(we && gpio_sel && !da[2]) begin
                    for(j=0;j<4;j=j+1) if(ws[j]) gpio_o[8*j+:8]<=dw[8*j+:8];
                end
                if(we && sys_sel) begin
                    if(!da[2]) begin
                        for(j=0;j<4;j=j+1) if(ws[j]) signature_o[8*j+:8]<=dw[8*j+:8];
                    end else if(ws[0] && dw[0]) bus_fault_o<=0;
                end
            end
        end
    end
    always_ff @(posedge clk_i) begin : ram_write
        integer k;
        if(rst_ni && dv && we && ram_sel)
            for(k=0;k<4;k=k+1) if(ws[k]) ram[(da-RAM_BASE)>>2][8*k+:8]<=dw[8*k+:8];
    end
    nf_uart_tx #(.CLKS_PER_BIT(UART_CLKS_PER_BIT)) uart0(
        .clk_i(clk_i),.rst_ni(rst_ni),.write_i(dv&&we&&uart_sel&&!da[2]&&ws[0]),
        .data_i(dw[7:0]),.ready_o(uart_ready),.tx_o(uart_tx_o));
    nf_timer timer0(.clk_i(clk_i),.rst_ni(rst_ni),.write_i(dv&&we&&timer_sel),
        .offset_i(da[3:0]),.strb_i(ws),.wdata_i(dw),.rdata_o(timer_read));
    rv32_core cpu(.clk_i(clk_i),.rst_ni(rst_ni),.instr_addr_o(ia),.instr_rdata_i(id),
        .data_valid_o(dv),.data_we_o(we),.data_wstrb_o(ws),.data_addr_o(da),.data_wdata_o(dw),
        .data_rdata_i(dr),.halted_o(halted_o),.halt_reason_o(halt_reason_o));
endmodule
