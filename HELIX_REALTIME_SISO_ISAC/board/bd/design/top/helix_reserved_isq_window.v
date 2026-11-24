`timescale 1ns/1ps
`default_nettype none

// AXM v1.1 retains the legacy window number. Presence and version both read
// zero for this continuous platform. The TCC1 window owns continuous state.
module helix_reserved_isq_window (
    input wire clk,
    input wire resetn,
    input wire [11:0] s_awaddr,
    input wire [2:0] s_awprot,
    input wire s_awvalid,
    output wire s_awready,
    input wire [31:0] s_wdata,
    input wire [3:0] s_wstrb,
    input wire s_wvalid,
    output wire s_wready,
    output wire [1:0] s_bresp,
    output wire s_bvalid,
    input wire s_bready,
    input wire [11:0] s_araddr,
    input wire [2:0] s_arprot,
    input wire s_arvalid,
    output wire s_arready,
    output wire [31:0] s_rdata,
    output wire [1:0] s_rresp,
    output wire s_rvalid,
    input wire s_rready
);
    localparam [1:0] OKAY=2'b00, DECERR=2'b11;
    reg aw_pending=0, w_pending=0, write_reply=0, read_reply=0;
    reg [1:0] read_response=OKAY;

    assign s_awready=resetn && !aw_pending && !write_reply;
    assign s_wready=resetn && !w_pending && !write_reply;
    assign s_bvalid=resetn && write_reply;
    assign s_bresp=DECERR;
    assign s_arready=resetn && !read_reply;
    assign s_rvalid=resetn && read_reply;
    assign s_rdata=32'd0;
    assign s_rresp=read_response;

    always @(posedge clk or negedge resetn) begin
        if (!resetn) begin
            aw_pending<=0;
            w_pending<=0;
            write_reply<=0;
            read_reply<=0;
            read_response<=OKAY;
        end else begin
            if (s_awvalid && s_awready) aw_pending<=1;
            if (s_wvalid && s_wready) w_pending<=1;
            if (aw_pending && w_pending) begin
                aw_pending<=0;
                w_pending<=0;
                write_reply<=1;
            end else if (s_bvalid && s_bready) begin
                write_reply<=0;
            end
            if (s_arvalid && s_arready) begin
                read_reply<=1;
                read_response<=(s_araddr==12'h000 || s_araddr==12'h004) ? OKAY : DECERR;
            end else if (s_rvalid && s_rready) begin
                read_reply<=0;
            end
        end
    end
endmodule

`default_nettype wire
