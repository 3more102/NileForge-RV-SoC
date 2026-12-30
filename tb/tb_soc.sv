`timescale 1ns/1ps
module tb_soc;
    localparam integer DIV=16;
    reg clk=0, rst_n=0;
    always #5 clk=~clk;
    wire [31:0] gpio, sig, fault_sig, fault_gpio;
    wire tx,halt,bf, fault_tx,fault_halt,fault_bf;
    wire [2:0] reason,fault_reason;
    nileforge_soc #(.UART_CLKS_PER_BIT(DIV)) dut(
        .clk_i(clk),.rst_ni(rst_n),.gpio_i(32'h000000a5),.gpio_o(gpio),
        .uart_tx_o(tx),.halted_o(halt),.halt_reason_o(reason),.signature_o(sig),.bus_fault_o(bf));
    nileforge_soc #(.ROM_INIT("firmware/images/fault.hex"),.UART_CLKS_PER_BIT(DIV)) fault_dut(
        .clk_i(clk),.rst_ni(rst_n),.gpio_i(32'b0),.gpio_o(fault_gpio),
        .uart_tx_o(fault_tx),.halted_o(fault_halt),.halt_reason_o(fault_reason),.signature_o(fault_sig),.bus_fault_o(fault_bf));
    integer received=0, k, cycles=0;
    reg [7:0] captured [0:4];
    reg [7:0] ch;
    always @(posedge clk) if(rst_n&&!halt) cycles=cycles+1;
    initial begin
        wait(rst_n);
        repeat(5) begin
            @(negedge tx);
            #(DIV*15);
            for(k=0;k<8;k=k+1) begin
                ch[k]=tx;
                #(DIV*10);
            end
            if(tx!==1'b1) $fatal(1,"UART stop bit was low");
            captured[received]=ch;received=received+1;
        end
    end
    initial begin
        if ($test$plusargs("VCD")) begin
            $dumpfile("build/demo.vcd");
            $dumpvars(0,clk,rst_n,tx,halt,reason,gpio,sig,bf,dut.ia,dut.da,dut.dv,dut.we,dut.ws,
                      dut.timer0.count_q,dut.timer0.pending_q,dut.uart0.bits_q);
        end
    end
    initial begin
        repeat(3) @(negedge clk);
        rst_n=1;
        fork
            begin
                wait(halt && fault_halt);
                #1;
                if(reason!==3'd1 || sig!==32'h4e494c45 || gpio!==32'h11223344 || bf!==0)
                    $fatal(1,"demo failure: reason=%d signature=%h gpio=%h bus_fault=%b",reason,sig,gpio,bf);
                if(received!==5 || {captured[0],captured[1],captured[2],captured[3],captured[4]}!==40'h4e494c450a)
                    $fatal(1,"UART content failure; got %d bytes",received);
                if(dut.ram[0]!==32'h12348078) $fatal(1,"RAM byte lane mismatch");
                if(dut.timer0.pending_q!==0 || dut.timer0.enable_q!==0) $fatal(1,"timer cleanup mismatch");
                if(fault_reason!==3'd4 || fault_sig!==0 || fault_bf!==0)
                    $fatal(1,"misaligned read didn't halt without bus side effect");
                $display("PASS demo: cycles=%0d reason=%d signature=%h gpio=%h UART=NILE",cycles,reason,sig,gpio);
                $display("PASS alignment halt: reason=%0d, no bus side effect",fault_reason);
                $finish;
            end
            begin
                repeat(3000) @(posedge clk);
                $fatal(1,"Timeout");
            end
        join
    end
endmodule
