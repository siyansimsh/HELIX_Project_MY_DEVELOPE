`timescale 1ns/1ps
`default_nettype none

// PS DMA reply lanes for the shared HRT/legacy/RXR1 MAC owner.
// Both event register banks and the MAC accounting belong to udp_clk.
module ps_reply_mac_lanes #(
    parameter [47:0] DEST_MAC=0, SOURCE_MAC=0,
    parameter [31:0] SOURCE_IP=0, DEST_IP=0,
    parameter [15:0] SOURCE_PORT=0, DEST_PORT=0,
    parameter integer OWNER_BITS=3
) (
    input wire udp_clk, udp_resetn,
    input wire [63:0] dma_tx_data,
    input wire [7:0] dma_tx_keep,
    input wire dma_tx_valid, dma_tx_last,
    output wire dma_tx_ready,
    output wire [63:0] hrt_data, legacy_data,
    output wire [7:0] hrt_keep, legacy_keep,
    output wire hrt_valid, hrt_last, hrt_user, legacy_valid, legacy_last, legacy_user,
    input wire hrt_ready, legacy_ready,
    input wire [191:0] owner_enqueued, owner_completed,
    input wire [2:0] owner_idle,
    input wire [31:0] mac_faults,
    output wire [31:0] udp_reply_causes,
    output wire [1:0] event_irq,
    // Packed, independent AXI-Lite control ports: 0 = HWE1, 1 = LWE1.
    input wire [23:0] s_awaddr, s_araddr,
    input wire [63:0] s_wdata,
    input wire [7:0] s_wstrb,
    input wire [1:0] s_awvalid, s_wvalid, s_bready, s_arvalid, s_rready,
    output wire [1:0] s_awready, s_wready, s_bvalid, s_arready, s_rvalid,
    output wire [63:0] s_rdata,
    output wire [3:0] s_bresp, s_rresp
);
    wire [63:0] hrt_dma_data;
    wire hrt_dma_valid, hrt_dma_last, hrt_dma_ready;
    wire [31:0] reply_data, dma_faults;
    wire reply_valid, reply_ready;
    ps_bulk_dma_tx_path tx_dma (
        .clk(udp_clk), .resetn(udp_resetn), .dma_tx_data(dma_tx_data), .dma_tx_keep(dma_tx_keep),
        .dma_tx_valid(dma_tx_valid), .dma_tx_last(dma_tx_last), .dma_tx_ready(dma_tx_ready),
        .hrt_dma_data(hrt_dma_data), .hrt_dma_valid(hrt_dma_valid), .hrt_dma_last(hrt_dma_last),
        .hrt_dma_ready(hrt_dma_ready), .ps_reply_data(reply_data), .ps_reply_valid(reply_valid),
        .ps_reply_ready(reply_ready), .faults(dma_faults), .tx_committed(), .tx_delivered(),
        .hrt_routed(), .reply_routed()
    );

    wire [63:0] hrt_payload, hrt_accepted, hrt_submitted, hrt_serialized;
    wire [7:0] hrt_payload_keep;
    wire hrt_payload_valid, hrt_payload_last, hrt_payload_user, hrt_payload_ready;
    wire hrt_permit, hrt_unpack_ready;
    wire [31:0] hrt_unpack_faults, hrt_packet_faults, hwe_faults;
    assign hrt_dma_ready = hrt_permit && hrt_unpack_ready;
    control_reply_stream #(.PEER_IP(DEST_IP), .PEER_PORT(DEST_PORT), .LOCAL_PORT(SOURCE_PORT)) hrt_unpack (
        .clk(udp_clk), .resetn(udp_resetn), .s_data(hrt_dma_data), .s_keep(8'hff),
        .s_valid(hrt_dma_valid && hrt_permit), .s_last(hrt_dma_last), .s_user(1'b0), .s_ready(hrt_unpack_ready),
        .m_data(hrt_payload), .m_keep(hrt_payload_keep), .m_valid(hrt_payload_valid), .m_last(hrt_payload_last),
        .m_user(hrt_payload_user), .m_ready(hrt_payload_ready), .peer_ip(), .peer_port(), .local_port(),
        .accepted(hrt_accepted), .submitted(hrt_submitted), .faults(hrt_unpack_faults), .exhausted()
    );
    control_reply_eth_egress #(
        .DEST_MAC(DEST_MAC), .SOURCE_MAC(SOURCE_MAC), .SOURCE_IP(SOURCE_IP), .DEST_IP(DEST_IP),
        .SOURCE_PORT(SOURCE_PORT), .DEST_PORT(DEST_PORT)
    ) hrt_packet (
        .udp_clk(udp_clk), .udp_resetn(udp_resetn), .s_data(hrt_payload), .s_keep(hrt_payload_keep),
        .s_valid(hrt_payload_valid), .s_last(hrt_payload_last), .s_user(hrt_payload_user), .s_ready(hrt_payload_ready),
        .m_data(hrt_data), .m_keep(hrt_keep), .m_valid(hrt_valid), .m_last(hrt_last), .m_user(hrt_user),
        .m_ready(hrt_ready), .accepted_packets(), .completed_packets(hrt_serialized), .idle(),
        .faults(hrt_packet_faults), .fatal_level()
    );
    hrt_wire_event_csr #(.PEER_IP(DEST_IP), .PEER_PORT(DEST_PORT), .LOCAL_PORT(SOURCE_PORT)) hwe (
        .clk(udp_clk), .resetn(udp_resetn), .hrt_data(hrt_dma_data), .hrt_keep(8'hff),
        .hrt_valid(hrt_dma_valid && hrt_permit), .hrt_offer(hrt_dma_valid), .hrt_ready(hrt_unpack_ready),
        .hrt_last(hrt_dma_last), .hrt_user(1'b0), .accepted(hrt_accepted), .submitted(hrt_submitted),
        .serialized(hrt_serialized), .enqueued(owner_enqueued[0+:64]), .completed(owner_completed[0+:64]),
        .hrt_idle(owner_idle[0]), .source_faults(dma_faults | hrt_unpack_faults | hrt_packet_faults | mac_faults),
        .permit(hrt_permit), .irq(event_irq[0]), .fatal(hwe_faults),
        .s_awaddr(s_awaddr[0+:12]), .s_awvalid(s_awvalid[0]), .s_awready(s_awready[0]),
        .s_wdata(s_wdata[0+:32]), .s_wstrb(s_wstrb[0+:4]), .s_wvalid(s_wvalid[0]), .s_wready(s_wready[0]),
        .s_bresp(s_bresp[0+:2]), .s_bvalid(s_bvalid[0]), .s_bready(s_bready[0]),
        .s_araddr(s_araddr[0+:12]), .s_arvalid(s_arvalid[0]), .s_arready(s_arready[0]),
        .s_rdata(s_rdata[0+:32]), .s_rresp(s_rresp[0+:2]), .s_rvalid(s_rvalid[0]), .s_rready(s_rready[0])
    );

    wire [63:0] legacy_accepted, legacy_serialized, legacy_ps_enqueued, legacy_ps_completed;
    wire [63:0] legacy_ticket, completed_ticket;
    wire [31:0] legacy_packet_faults, legacy_tracker_faults, lwe_faults;
    wire legacy_permit, legacy_tapped, legacy_packet_ready, legacy_packet_idle;
    assign reply_ready = legacy_permit && legacy_packet_ready;
    legacy_ps_eth_egress #(
        .DEST_MAC(DEST_MAC), .SOURCE_MAC(SOURCE_MAC), .SOURCE_IP(SOURCE_IP), .DEST_IP(DEST_IP),
        .SOURCE_PORT(SOURCE_PORT), .DEST_PORT(DEST_PORT)
    ) legacy_packet (
        .udp_clk(udp_clk), .udp_resetn(udp_resetn), .s_data({32'd0,reply_data}), .s_keep(8'h0f),
        .s_valid(reply_valid && legacy_permit), .s_last(1'b1), .s_user(1'b0), .s_ready(legacy_packet_ready),
        .m_data(legacy_data), .m_keep(legacy_keep), .m_valid(legacy_valid), .m_last(legacy_last), .m_user(legacy_user),
        .m_ready(legacy_ready), .accepted_packets(legacy_accepted), .completed_packets(legacy_serialized),
        .idle(legacy_packet_idle), .faults(legacy_packet_faults), .fatal_level()
    );
    // This lane owns PS replies only. Any future ARP/RF arbitration belongs
    // before the tracker so the origin bit follows the accepted LAST.
    legacy_frame_tracker #(.BITS(OWNER_BITS)) legacy_origin (
        .clk(udp_clk), .resetn(udp_resetn), .valid(legacy_valid), .ready(legacy_ready),
        .last(legacy_last), .user(legacy_user), .origin_ps(1'b1),
        .ps_ticket(legacy_ticket), .ps_tapped(legacy_tapped),
        .lane_enqueued(owner_enqueued[64+:64]), .lane_completed(owner_completed[64+:64]),
        .ps_enqueued(legacy_ps_enqueued), .ps_completed(legacy_ps_completed),
        .completed_ticket(completed_ticket), .faults(legacy_tracker_faults), .pending()
    );
    legacy_wire_event_csr lwe (
        .clk(udp_clk), .resetn(udp_resetn), .reply_data(reply_data), .reply_offer(reply_valid),
        .reply_valid(reply_valid && legacy_permit), .reply_ready(legacy_packet_ready),
        .accepted(legacy_accepted), .serialized(legacy_serialized),
        .enqueued(legacy_ps_enqueued), .completed(legacy_ps_completed), .completed_ticket(completed_ticket),
        .reply_idle(legacy_packet_idle && owner_idle[1]),
        .source_faults(dma_faults | legacy_packet_faults | legacy_tracker_faults | mac_faults),
        .permit(legacy_permit), .irq(event_irq[1]), .fatal(lwe_faults), .ticket(legacy_ticket), .tapped(legacy_tapped),
        .s_awaddr(s_awaddr[12+:12]), .s_awvalid(s_awvalid[1]), .s_awready(s_awready[1]),
        .s_wdata(s_wdata[32+:32]), .s_wstrb(s_wstrb[4+:4]), .s_wvalid(s_wvalid[1]), .s_wready(s_wready[1]),
        .s_bresp(s_bresp[2+:2]), .s_bvalid(s_bvalid[1]), .s_bready(s_bready[1]),
        .s_araddr(s_araddr[12+:12]), .s_arvalid(s_arvalid[1]), .s_arready(s_arready[1]),
        .s_rdata(s_rdata[32+:32]), .s_rresp(s_rresp[2+:2]), .s_rvalid(s_rvalid[1]), .s_rready(s_rready[1])
    );
    // Match the existing platform cause categories for these UDP sources.
    assign udp_reply_causes = (legacy_packet_faults != 0 ? 32'h00000008 : 0) |
                              (hwe_faults != 0 ? 32'h00000040 : 0) |
                              (dma_faults != 0 ? 32'h00001000 : 0) |
                              ((lwe_faults | legacy_tracker_faults) != 0 ? 32'h00004000 : 0);
endmodule

`default_nettype wire
