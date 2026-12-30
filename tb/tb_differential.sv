`timescale 1ns/1ps
module tb_differential;
    reg clk=0,rst_n=0;
    always #5 clk=~clk;
    wire [31:0] gpio,sig;
    wire tx,halt,bf;
    wire [2:0] reason;
    string image;
    integer i, cycles=0;
    nileforge_soc dut(.clk_i(clk),.rst_ni(rst_n),.gpio_i(32'h000000a5),.gpio_o(gpio),
        .uart_tx_o(tx),.halted_o(halt),.halt_reason_o(reason),.signature_o(sig),.bus_fault_o(bf));
    always @(posedge clk) if(rst_n&&!halt)cycles=cycles+1;
    initial begin
        if(!$value$plusargs("IMAGE=%s",image))$fatal(1,"IMAGE required");
        #1; $readmemh(image,dut.rom);
        repeat(3)@(negedge clk); rst_n=1;
        fork
            begin
                wait(halt);#1;
                $display("STATE %08h %0d %0d %08h %08h %0d",dut.ia,cycles,reason,gpio,sig,bf);
                for(i=0;i<32;i=i+1)$display("REG %0d %08h",i,dut.cpu.regs[i]);
                for(i=0;i<16;i=i+1)$display("RAM %0d %08h",i,dut.ram[i]);
                $finish;
            end
            begin
                repeat(2000)@(posedge clk);
                $fatal(1,"differential timeout");
            end
        join
    end
endmodule
