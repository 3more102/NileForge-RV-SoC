`timescale 1ns/1ps
// C SDK integration bench, compiled ROM (build/hello.hex) from actual RV32I GCC.
module tb_c_sdk;
    localparam integer DIV=16;
    reg clk=0,rst_n=0;
    always #5 clk=~clk;
    wire [31:0] gpio,sig;
    wire tx,halt,bf;
    wire [2:0] reason;
    nileforge_soc #(.ROM_INIT("build/hello.hex"),.UART_CLKS_PER_BIT(DIV)) dut(
        .clk_i(clk),.rst_ni(rst_n),.gpio_i(32'h000000a5),.gpio_o(gpio),
        .uart_tx_o(tx),.halted_o(halt),.halt_reason_o(reason),.signature_o(sig),.bus_fault_o(bf));
    integer received=0,k,i,cycles=0;
    reg [7:0] captured[0:4];
    reg [7:0] ch;
    always @(posedge clk) if(rst_n&&!halt)cycles=cycles+1;
    initial begin
        wait(rst_n);
        repeat(5) begin
            @(negedge tx);
            #(DIV*15);
            for(k=0;k<8;k=k+1) begin ch[k]=tx; #(DIV*10); end
            if(tx!==1'b1)$fatal(1,"UART stop bit low");
            captured[received]=ch;received=received+1;
        end
    end
    initial begin
        if($test$plusargs("VCD")) begin
            $dumpfile("build/c_sdk.vcd");
            $dumpvars(0,clk,rst_n,tx,halt,reason,gpio,sig,bf,dut.ia,dut.da,dut.dv,dut.we,dut.ws,
                      dut.timer0.count_q,dut.timer0.pending_q,dut.uart0.bits_q);
        end
        repeat(3)@(negedge clk);rst_n=1;
        fork
            begin
                wait(halt);#1;
                if(reason!==3'd1 || sig!==32'h4e494c45 || gpio!==32'h11223344 || bf!==0)
                    $fatal(1,"compiled firmware failed: reason=%d signature=%h GPIO=%h fault=%b",reason,sig,gpio,bf);
                if(received!==5 || {captured[0],captured[1],captured[2],captured[3],captured[4]}!==40'h4e494c450a)
                    $fatal(1,"compiled firmware UART failed: %0d bytes",received);
                if(dut.timer0.pending_q!==0 || dut.timer0.enable_q!==0)$fatal(1,"timer cleanup");
                if(dut.cpu.regs[2]!==32'h20001000)$fatal(1,"stack pointer not restored");
                $display("STATE %08h %0d %0d %08h %08h %0d",dut.ia,cycles,reason,gpio,sig,bf);
                for(i=0;i<32;i=i+1)$display("REG %0d %08h",i,dut.cpu.regs[i]);
                for(i=0;i<1024;i=i+1)$display("RAM %0d %08h",i,dut.ram[i]);
                for(i=0;i<5;i=i+1)$display("UART %0d %02h",i,captured[i]);
                $display("PASS compiled C SDK: cycles=%0d signature=%h gpio=%h UART=NILE",cycles,sig,gpio);
                $finish;
            end
            begin repeat(4000)@(posedge clk);$fatal(1,"compiled firmware timeout");end
        join
    end
endmodule
