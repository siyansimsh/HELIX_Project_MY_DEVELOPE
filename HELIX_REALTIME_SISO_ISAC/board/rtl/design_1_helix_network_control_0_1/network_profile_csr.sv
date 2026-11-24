`timescale 1ns/1ps
// UDP-domain endpoint profile. The programmed tuple is immutable for the
// same cold lifetime as HWE1 and LWE1. Only the observed UDP IP may change.
module network_profile_csr (
    input wire clk, resetn,
    input wire [31:0] live_local_ip,
    output wire profile_ready, output wire [31:0] faults,
    output wire [63:0] nonce,
    output wire [31:0] local_ip, peer_ip,
    output wire [47:0] peer_mac,
    output wire [15:0] hrc_peer_port, legacy_peer_port,
    input wire [11:0] s_awaddr, input wire s_awvalid, output wire s_awready,
    input wire [31:0] s_wdata, input wire [3:0] s_wstrb, input wire s_wvalid, output wire s_wready,
    output reg [1:0] s_bresp = 0, output reg s_bvalid = 0, input wire s_bready,
    input wire [11:0] s_araddr, input wire s_arvalid, output wire s_arready,
    output reg [31:0] s_rdata = 0, output reg [1:0] s_rresp = 0, output reg s_rvalid = 0, input wire s_rready
);
    localparam [31:0] MAGIC = 32'h3154454e, VERSION = 32'h00010000;
    localparam [31:0] BAD_ACCESS = 1, BAD_COMMIT = 2, IP_CHANGED = 4, WARM_RESET = 8;
    reg bound = 0, reset_seen = 0;
    reg [31:0] fault_bits = 0, next_faults;
    reg [31:0] previous_ip = 0;
    reg [223:0] staged = 0;
    reg [6:0] written = 0;
    reg [11:0] address = 0;
    reg [31:0] data = 0;
    reg [3:0] strobe = 0;
    reg have_address = 0, have_data = 0;

    assign nonce = staged[0+:64];
    assign local_ip = staged[64+:32];
    assign peer_ip = staged[96+:32];
    assign peer_mac = staged[128+:48];
    assign hrc_peer_port = staged[176+:16];
    assign legacy_peer_port = staged[192+:16];
    wire observed_match = live_local_ip == local_ip && previous_ip == local_ip;
    wire changed = bound && live_local_ip != local_ip;
    wire reset_while_bound = bound && !resetn;
    always @(posedge clk or posedge reset_while_bound)
        if (reset_while_bound) reset_seen <= 1'b1;
    assign faults = fault_bits | (reset_seen ? WARM_RESET : 0) | (changed ? IP_CHANGED : 0);
    assign profile_ready = resetn && bound && faults == 0;

    assign s_awready = resetn && !have_address && !s_bvalid;
    assign s_wready = resetn && !have_data && !s_bvalid;
    assign s_arready = resetn && !s_rvalid;
    wire [2:0] stage_word = address[4:2];

    function automatic ipv4_unicast(input [31:0] ip);
        ipv4_unicast = ip[31:24] != 0 && ip[31:24] != 127 && ip[31:24] < 224;
    endfunction
    wire tuple_valid = nonce != 0 && ipv4_unicast(local_ip) && ipv4_unicast(peer_ip) && local_ip != peer_ip &&
        peer_mac != 0 && !peer_mac[40] && peer_mac != 48'h020000000000 && staged[223:208] == 0 &&
        hrc_peer_port != 0 && legacy_peer_port != 0;

    always @(posedge clk) begin
        previous_ip <= live_local_ip;
        next_faults = faults;
        if (!resetn) begin
            have_address <= 0;
            have_data <= 0;
            s_bvalid <= 0;
            s_rvalid <= 0;
            if (!bound) written <= 0;
        end else begin
            if (s_awvalid && s_awready) begin address <= s_awaddr; have_address <= 1; end
            if (s_wvalid && s_wready) begin data <= s_wdata; strobe <= s_wstrb; have_data <= 1; end
            if (s_bready && s_bvalid) s_bvalid <= 0;
            if (s_rready && s_rvalid) s_rvalid <= 0;
            if (have_address && have_data && !s_bvalid) begin
                have_address <= 0;
                have_data <= 0;
                s_bvalid <= 1;
                s_bresp <= 0;
                if (strobe == 0) begin
                    // Empty byte strobes have no effect.
                end else if (strobe != 15 || address[1:0] != 0 || bound || faults != 0) begin
                    s_bresp <= 2;
                    next_faults = next_faults | BAD_ACCESS;
                end else if (address >= 12'h040 && address <= 12'h058 && !written[stage_word]) begin
                    staged[stage_word*32+:32] <= data;
                    written[stage_word] <= 1;
                end else if (address == 12'h030 && data == 1 && written == 7'h7f && tuple_valid && observed_match) begin
                    bound <= 1;
                end else begin
                    s_bresp <= 2;
                    next_faults = next_faults | BAD_COMMIT;
                end
            end
            if (s_arvalid && s_arready) begin
                s_rvalid <= 1;
                s_rresp <= 0;
                s_rdata <= 0;
                case (s_araddr)
                    12'h000: s_rdata <= MAGIC;
                    12'h004: s_rdata <= VERSION;
                    12'h008: s_rdata <= {30'd0, profile_ready, bound};
                    12'h00c: s_rdata <= faults;
                    12'h010: s_rdata <= nonce[31:0];
                    12'h014: s_rdata <= nonce[63:32];
                    12'h018: s_rdata <= local_ip;
                    12'h01c: s_rdata <= peer_ip;
                    12'h020: s_rdata <= peer_mac[31:0];
                    12'h024: s_rdata <= {hrc_peer_port, peer_mac[47:32]};
                    12'h028: s_rdata <= {16'd0, legacy_peer_port};
                    12'h02c: s_rdata <= live_local_ip;
                    12'h034: s_rdata <= {25'd0, written};
                    default: s_rresp <= 2;
                endcase
            end
        end
        fault_bits <= next_faults;
    end
endmodule
