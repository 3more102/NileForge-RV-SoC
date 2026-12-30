// SPDX-License-Identifier: MIT
// 8N1 transmitter; no receive path. Writes while busy are ignored.
module nf_uart_tx #(parameter integer CLKS_PER_BIT=16)(
    input logic clk_i, rst_ni, write_i,
    input logic [7:0] data_i,
    output logic ready_o, tx_o
);
    integer count_q;
    logic [3:0] bits_q;
    logic [9:0] shift_q;
    assign ready_o = (bits_q == 0);
    assign tx_o = shift_q[0];
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin count_q <= 0; bits_q <= 0; shift_q <= 10'h3ff; end
        else if (ready_o) begin
            if (write_i) begin
                shift_q <= {1'b1,data_i,1'b0};
                bits_q <= 10;
                count_q <= CLKS_PER_BIT-1;
            end
        end else if (count_q == 0) begin
            shift_q <= {1'b1,shift_q[9:1]};
            bits_q <= bits_q - 1'b1;
            count_q <= CLKS_PER_BIT-1;
        end else count_q <= count_q-1;
    end
endmodule
