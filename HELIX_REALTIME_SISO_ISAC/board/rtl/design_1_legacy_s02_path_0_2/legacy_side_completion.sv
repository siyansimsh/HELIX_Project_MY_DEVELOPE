`default_nettype none
module legacy_side_completion #(
    parameter COUNT_WIDTH = 20
) (
    input  wire clk,
    input  wire resetn,
    input  wire terminal_accepted,
    input  wire take,
    output wire available,
    output reg  overflow
);
    reg [COUNT_WIDTH-1:0] pending;
    wire consume = take && available;
    assign available = resetn && !overflow && (|pending);

    always @(posedge clk) begin
        if (!resetn) begin
            pending <= 0;
            overflow <= 0;
        end else if (!overflow) begin
            case ({terminal_accepted, consume})
                2'b10: begin
                    if (&pending)
                        overflow <= 1;
                    else
                        pending <= pending + 1'b1;
                end
                2'b01: pending <= pending - 1'b1;
                default: ;
            endcase
        end
    end
endmodule
`default_nettype wire
