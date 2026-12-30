`timescale 1ns/1ps
module tb_peripherals;
    reg clk=0,rst_n=0,wr=0,uart_wr=0;
    always #5 clk=~clk;
    reg [3:0] offset=0,strb=0;
    reg [31:0] data=0;
    wire [31:0] rd;
    wire uart_ready,uart_tx;
    nf_timer timer(.clk_i(clk),.rst_ni(rst_n),.write_i(wr),.offset_i(offset),.strb_i(strb),.wdata_i(data),.rdata_o(rd));
    nf_uart_tx #(.CLKS_PER_BIT(2)) transmitter(.clk_i(clk),.rst_ni(rst_n),.write_i(uart_wr),.data_i(data[7:0]),.ready_o(uart_ready),.tx_o(uart_tx));
    task write_timer(input [3:0] off,input [3:0] s,input [31:0] value);
        begin
            @(negedge clk);offset=off;strb=s;data=value;wr=1;
            @(negedge clk);wr=0;
        end
    endtask
    task expect_timer(input [3:0] off,input [31:0] expected);
        begin offset=off; #1;if(rd!==expected)$fatal(1,"timer offset %h got %h expected %h",off,rd,expected);end
    endtask
    initial begin
        repeat(2) @(negedge clk);rst_n=1;
        expect_timer(0,0);expect_timer(4,32'hffffffff);expect_timer(8,0);expect_timer(12,0);
        write_timer(4,4'b0011,32'h00000003);expect_timer(4,32'hffff0003);
        write_timer(4,4'b1100,0);expect_timer(4,3);
        write_timer(8,1,1);
        repeat(3) @(negedge clk);
        expect_timer(0,3);expect_timer(12,1);
        write_timer(8,1,0); expect_timer(0,5);
        write_timer(12,1,1);expect_timer(12,0);
        write_timer(0,15,32'hffffffff);expect_timer(0,32'hffffffff);
        write_timer(4,15,0);
        write_timer(8,1,1);@(negedge clk);expect_timer(0,0);expect_timer(12,1);
        @(negedge clk);data=32'h55;uart_wr=1;
        @(negedge clk);uart_wr=0;
        if(uart_ready!==0 || uart_tx!==0)$fatal(1,"UART start");
        repeat(20) @(negedge clk);
        if(uart_ready!==1 || uart_tx!==1)$fatal(1,"UART ready after frame");
        $display("PASS timer reset, strobes, compare, W1C, wrap and UART frame timing");
        $finish;
    end
endmodule
