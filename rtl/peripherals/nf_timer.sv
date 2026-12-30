// SPDX-License-Identifier: MIT
// Free-running 32-bit timer with sticky equality event. Polling only.
module nf_timer(
    input logic clk_i, rst_ni, write_i,
    input logic [3:0] offset_i, strb_i,
    input logic [31:0] wdata_i,
    output logic [31:0] rdata_o
);
    logic [31:0] count_q, compare_q;
    logic enable_q, pending_q;
    function automatic [31:0] merge_bytes(input [31:0] old_v, new_v, input [3:0] strb);
        integer i;
        begin
            merge_bytes = old_v;
            for(i=0;i<4;i=i+1)
                if(strb[i]) merge_bytes[8*i+:8] = new_v[8*i+:8];
        end
    endfunction
    always_comb begin
        case(offset_i[3:2])
            0: rdata_o=count_q;
            1: rdata_o=compare_q;
            2: rdata_o={31'b0,enable_q};
            3: rdata_o={31'b0,pending_q};
            default:rdata_o=0;
        endcase
    end
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if(!rst_ni) begin count_q<=0; compare_q<=32'hffff_ffff; enable_q<=0; pending_q<=0; end
        else begin
            if(enable_q) begin
                count_q<=count_q+1'b1;
                if(count_q+1'b1==compare_q) pending_q<=1;
            end
            if(write_i) case(offset_i[3:2])
                0: count_q<=merge_bytes(count_q,wdata_i,strb_i);
                1: compare_q<=merge_bytes(compare_q,wdata_i,strb_i);
                2: if(strb_i[0]) enable_q<=wdata_i[0];
                3: if(strb_i[0] && wdata_i[0]) pending_q<=0;
            endcase
        end
    end
endmodule
