`timescale 1ns/1ps
`default_nettype none
module helix_network_rxr_control_mount (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_BUSIF s_net:s_hwe:s_lwe:s_hrc:s_dma:s_decoded_ps:m_hre:m_ps:m_hrt:m_legacy_ps, ASSOCIATED_RESET udp_resetn" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW" *)
    input wire udp_resetn,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_net, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_net_awaddr,
    input wire [2:0] s_net_awprot,
    input wire s_net_awvalid,
    output wire s_net_awready,
    input wire [31:0] s_net_wdata,
    input wire [3:0] s_net_wstrb,
    input wire s_net_wvalid,
    output wire s_net_wready,
    output wire [1:0] s_net_bresp,
    output wire s_net_bvalid,
    input wire s_net_bready,
    input wire [11:0] s_net_araddr,
    input wire [2:0] s_net_arprot,
    input wire s_net_arvalid,
    output wire s_net_arready,
    output wire [31:0] s_net_rdata,
    output wire [1:0] s_net_rresp,
    output wire s_net_rvalid,
    input wire s_net_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_hwe, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_hwe_awaddr,
    input wire [2:0] s_hwe_awprot,
    input wire s_hwe_awvalid,
    output wire s_hwe_awready,
    input wire [31:0] s_hwe_wdata,
    input wire [3:0] s_hwe_wstrb,
    input wire s_hwe_wvalid,
    output wire s_hwe_wready,
    output wire [1:0] s_hwe_bresp,
    output wire s_hwe_bvalid,
    input wire s_hwe_bready,
    input wire [11:0] s_hwe_araddr,
    input wire [2:0] s_hwe_arprot,
    input wire s_hwe_arvalid,
    output wire s_hwe_arready,
    output wire [31:0] s_hwe_rdata,
    output wire [1:0] s_hwe_rresp,
    output wire s_hwe_rvalid,
    input wire s_hwe_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_lwe, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, HAS_BURST 0, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_lwe_awaddr,
    input wire [2:0] s_lwe_awprot,
    input wire s_lwe_awvalid,
    output wire s_lwe_awready,
    input wire [31:0] s_lwe_wdata,
    input wire [3:0] s_lwe_wstrb,
    input wire s_lwe_wvalid,
    output wire s_lwe_wready,
    output wire [1:0] s_lwe_bresp,
    output wire s_lwe_bvalid,
    input wire s_lwe_bready,
    input wire [11:0] s_lwe_araddr,
    input wire [2:0] s_lwe_arprot,
    input wire s_lwe_arvalid,
    output wire s_lwe_arready,
    output wire [31:0] s_lwe_rdata,
    output wire [1:0] s_lwe_rresp,
    output wire s_lwe_rvalid,
    input wire s_lwe_rready,
    input wire [63:0] s_hrc_tdata,
    input wire [7:0] s_hrc_tkeep,
    input wire s_hrc_tvalid,
    output wire s_hrc_tready,
    input wire s_hrc_tlast,
    input wire s_hrc_tuser,
    input wire [63:0] s_dma_tdata,
    input wire [7:0] s_dma_tkeep,
    input wire s_dma_tvalid,
    output wire s_dma_tready,
    input wire s_dma_tlast,
    input wire [63:0] s_decoded_ps_tdata,
    input wire [7:0] s_decoded_ps_tkeep,
    input wire s_decoded_ps_tvalid,
    output wire s_decoded_ps_tready,
    input wire s_decoded_ps_tlast,
    input wire s_decoded_ps_tuser,
    output wire [63:0] m_hre_tdata,
    output wire [7:0] m_hre_tkeep,
    output wire m_hre_tvalid,
    input wire m_hre_tready,
    output wire m_hre_tlast,
    output wire [63:0] m_ps_tdata,
    output wire [7:0] m_ps_tkeep,
    output wire m_ps_tvalid,
    input wire m_ps_tready,
    output wire m_ps_tlast,
    output wire m_ps_tuser,
    output wire [63:0] m_hrt_tdata,
    output wire [7:0] m_hrt_tkeep,
    output wire m_hrt_tvalid,
    input wire m_hrt_tready,
    output wire m_hrt_tlast,
    output wire m_hrt_tuser,
    output wire [63:0] m_legacy_ps_tdata,
    output wire [7:0] m_legacy_ps_tkeep,
    output wire m_legacy_ps_tvalid,
    input wire m_legacy_ps_tready,
    output wire m_legacy_ps_tlast,
    output wire m_legacy_ps_tuser,
    input wire [31:0] live_local_ip,
    input wire legacy_header,
    input wire [31:0] legacy_src_ip,
    input wire [31:0] legacy_dst_ip,
    input wire [15:0] legacy_src_port,
    input wire [47:0] legacy_src_mac,
    input wire [31:0] external_udp_causes,
    input wire [191:0] owner_enqueued,
    input wire [191:0] owner_completed,
    input wire [2:0] owner_idle,
    input wire [63:0] ps_enqueued,
    input wire [63:0] ps_completed,
    input wire [63:0] ps_completed_ticket,
    input wire [31:0] mac_faults,
    input wire rxr_egress_fault,
    output wire [175:0] rxr_net_tuple,
    output wire profile_ready,
    output wire pbm_ps_header,
    output wire [63:0] ps_ticket,
    output wire ps_tapped,
    output wire event_irq,
    output wire [31:0] udp_causes
);
    localparam [47:0] LOCAL_MAC = 48'h020000000000;
    localparam [15:0] LOCAL_PORT = 16'd10000;
    wire [31:0] local_ip, peer_ip, profile_faults;
    wire [47:0] peer_mac;
    wire [15:0] hrc_peer_port, legacy_peer_port;
    wire [63:0] profile_nonce;
    assign rxr_net_tuple = {peer_mac, peer_ip, local_ip, profile_nonce};
    network_profile_csr net_profile (
        .clk(udp_clk), .resetn(udp_resetn), .live_local_ip(live_local_ip),
        .profile_ready(profile_ready), .faults(profile_faults), .nonce(profile_nonce),
        .local_ip(local_ip), .peer_ip(peer_ip), .peer_mac(peer_mac),
        .hrc_peer_port(hrc_peer_port), .legacy_peer_port(legacy_peer_port),
        .s_awaddr(s_net_awaddr),
        .s_awvalid(s_net_awvalid),
        .s_awready(s_net_awready),
        .s_wdata(s_net_wdata),
        .s_wstrb(s_net_wstrb),
        .s_wvalid(s_net_wvalid),
        .s_wready(s_net_wready),
        .s_bresp(s_net_bresp),
        .s_bvalid(s_net_bvalid),
        .s_bready(s_net_bready),
        .s_araddr(s_net_araddr),
        .s_arvalid(s_net_arvalid),
        .s_arready(s_net_arready),
        .s_rdata(s_net_rdata),
        .s_rresp(s_net_rresp),
        .s_rvalid(s_net_rvalid),
        .s_rready(s_net_rready)
    );

    wire control_ready, hrc_fault;
    assign s_hrc_tready = profile_ready && control_ready;
    sealed_control_rx #(.LOCAL_MAC(LOCAL_MAC)) hrc (
        .clk(udp_clk), .resetn(udp_resetn), .local_ip_cfg(local_ip), .peer_ip_cfg(peer_ip),
        .peer_mac_cfg(peer_mac), .peer_port_cfg(hrc_peer_port),
        .s_data(s_hrc_tdata), .s_keep(s_hrc_tkeep), .s_valid(s_hrc_tvalid && profile_ready),
        .s_last(s_hrc_tlast), .s_user(s_hrc_tuser), .s_ready(control_ready),
        .m_data(m_hre_tdata), .m_keep(m_hre_tkeep), .m_valid(m_hre_tvalid), .m_last(m_hre_tlast),
        .m_ready(m_hre_tready), .fault(hrc_fault), .validated(), .rejected(), .envelopes(),
        .parser_errors(), .observed_header(), .observed_source_ip(), .observed_dest_ip(),
        .observed_source_port(), .observed_dest_port(), .observed_udp_length(), .observed_checksum(),
        .observed_ip_id(), .observed_flags(), .observed_fragment_offset()
    );

    // The 4-byte legacy reply belongs to the same configured legacy peer.
    // Consume unmatched UDP payloads through their LAST without publishing them.
    reg ps_active = 0, ps_selected = 0;
    wire ps_match = profile_ready && legacy_src_ip == peer_ip && legacy_dst_ip == local_ip &&
        legacy_src_port == legacy_peer_port && legacy_src_mac == peer_mac;
    assign pbm_ps_header = udp_resetn && legacy_header && ps_match;
    assign s_decoded_ps_tready = udp_resetn && ps_active && (!ps_selected || m_ps_tready);
    assign m_ps_tvalid = udp_resetn && ps_active && ps_selected && s_decoded_ps_tvalid;
    assign m_ps_tdata = s_decoded_ps_tdata;
    assign m_ps_tkeep = s_decoded_ps_tkeep;
    assign m_ps_tlast = s_decoded_ps_tlast;
    assign m_ps_tuser = s_decoded_ps_tuser;
    always @(posedge udp_clk) begin
        if (!udp_resetn) begin
            ps_active <= 0;
            ps_selected <= 0;
        end else if (legacy_header) begin
            ps_active <= 1;
            ps_selected <= ps_match;
        end else if (s_decoded_ps_tvalid && s_decoded_ps_tready && s_decoded_ps_tlast) begin
            ps_active <= 0;
            ps_selected <= 0;
        end
    end

    // An MM2S offer from before the committed lifetime is never adopted.
    reg foreign_dma = 0;
    always @(posedge udp_clk)
        if (udp_resetn && s_dma_tvalid && !profile_ready) foreign_dma <= 1;
    wire dma_ready;
    assign s_dma_tready = profile_ready && !foreign_dma && dma_ready;
    wire [63:0] hrt_dma;
    wire [31:0] legacy_reply, dma_faults;
    wire hrt_dma_valid, hrt_dma_last, hrt_dma_ready, legacy_offer, legacy_accept;
    ps_bulk_dma_tx_path tx_dma (
        .clk(udp_clk), .resetn(udp_resetn),
        .dma_tx_data(s_dma_tdata), .dma_tx_keep(s_dma_tkeep), .dma_tx_last(s_dma_tlast),
        .dma_tx_valid(s_dma_tvalid && profile_ready && !foreign_dma), .dma_tx_ready(dma_ready),
        .hrt_dma_data(hrt_dma), .hrt_dma_valid(hrt_dma_valid), .hrt_dma_last(hrt_dma_last), .hrt_dma_ready(hrt_dma_ready),
        .ps_reply_data(legacy_reply), .ps_reply_valid(legacy_offer), .ps_reply_ready(legacy_accept),
        .faults(dma_faults), .tx_committed(), .tx_delivered(), .hrt_routed(), .reply_routed()
    );

    wire hrt_permit, hrt_unpack_ready, hwe_irq, lwe_irq;
    wire [63:0] hrt_payload, hrt_accepted, hrt_submitted, hrt_serialized;
    wire [7:0] hrt_payload_keep;
    wire hrt_payload_valid, hrt_payload_last, hrt_payload_user, hrt_payload_ready;
    wire [31:0] unpack_faults, hrt_packet_faults, legacy_packet_faults, hwe_faults, lwe_faults;
    assign hrt_dma_ready = hrt_permit && hrt_unpack_ready;
    sealed_control_reply_stream hrt_unpack (
        .clk(udp_clk), .resetn(udp_resetn), .peer_ip_cfg(peer_ip), .peer_port_cfg(hrc_peer_port),
        .s_data(hrt_dma), .s_keep(8'hff), .s_valid(hrt_dma_valid && hrt_permit), .s_last(hrt_dma_last),
        .s_user(1'b0), .s_ready(hrt_unpack_ready), .m_data(hrt_payload), .m_keep(hrt_payload_keep),
        .m_valid(hrt_payload_valid), .m_last(hrt_payload_last), .m_user(hrt_payload_user), .m_ready(hrt_payload_ready),
        .peer_ip(), .peer_port(), .local_port(), .accepted(hrt_accepted), .submitted(hrt_submitted),
        .faults(unpack_faults), .exhausted()
    );
    sealed_eth_egress hrt_packet (
        .udp_clk(udp_clk), .udp_resetn(udp_resetn), .dest_mac(peer_mac), .source_mac(LOCAL_MAC),
        .source_ip(local_ip), .dest_ip(peer_ip), .source_port(LOCAL_PORT), .dest_port(hrc_peer_port),
        .s_data(hrt_payload), .s_keep(hrt_payload_keep), .s_valid(hrt_payload_valid), .s_last(hrt_payload_last),
        .s_user(hrt_payload_user), .s_ready(hrt_payload_ready),
        .m_data(m_hrt_tdata), .m_keep(m_hrt_tkeep), .m_valid(m_hrt_tvalid), .m_last(m_hrt_tlast),
        .m_user(m_hrt_tuser), .m_ready(m_hrt_tready), .accepted_packets(), .completed_packets(hrt_serialized),
        .idle(), .faults(hrt_packet_faults), .fatal_level()
    );
    sealed_hwe hwe (
        .clk(udp_clk), .resetn(udp_resetn), .profile_ready(profile_ready), .profile_nonce(profile_nonce),
        .peer_ip_cfg(peer_ip), .peer_port_cfg(hrc_peer_port), .hrt_data(hrt_dma), .hrt_keep(8'hff),
        .hrt_valid(hrt_dma_valid && hrt_permit), .hrt_offer(hrt_dma_valid), .hrt_ready(hrt_unpack_ready),
        .hrt_last(hrt_dma_last), .hrt_user(1'b0), .accepted(hrt_accepted), .submitted(hrt_submitted),
        .serialized(hrt_serialized), .enqueued(owner_enqueued[0+:64]), .completed(owner_completed[0+:64]),
        .hrt_idle(owner_idle[0]), .source_faults(dma_faults | unpack_faults | hrt_packet_faults | mac_faults | profile_faults),
        .permit(hrt_permit), .irq(hwe_irq), .fatal(hwe_faults),
        .s_awaddr(s_hwe_awaddr),
        .s_awvalid(s_hwe_awvalid),
        .s_awready(s_hwe_awready),
        .s_wdata(s_hwe_wdata),
        .s_wstrb(s_hwe_wstrb),
        .s_wvalid(s_hwe_wvalid),
        .s_wready(s_hwe_wready),
        .s_bresp(s_hwe_bresp),
        .s_bvalid(s_hwe_bvalid),
        .s_bready(s_hwe_bready),
        .s_araddr(s_hwe_araddr),
        .s_arvalid(s_hwe_arvalid),
        .s_arready(s_hwe_arready),
        .s_rdata(s_hwe_rdata),
        .s_rresp(s_hwe_rresp),
        .s_rvalid(s_hwe_rvalid),
        .s_rready(s_hwe_rready)
    );

    wire legacy_permit, legacy_packet_ready, legacy_packet_idle;
    wire [63:0] legacy_accepted, legacy_serialized;
    assign legacy_accept = legacy_permit && legacy_packet_ready;
    sealed_eth_egress #(.ALLOW_PARTIAL_LAST(1)) legacy_packet (
        .udp_clk(udp_clk), .udp_resetn(udp_resetn), .dest_mac(peer_mac), .source_mac(LOCAL_MAC),
        .source_ip(local_ip), .dest_ip(peer_ip), .source_port(LOCAL_PORT), .dest_port(legacy_peer_port),
        .s_data({32'd0,legacy_reply}), .s_keep(8'h0f), .s_valid(legacy_offer && legacy_permit),
        .s_last(1'b1), .s_user(1'b0), .s_ready(legacy_packet_ready),
        .m_data(m_legacy_ps_tdata), .m_keep(m_legacy_ps_tkeep), .m_valid(m_legacy_ps_tvalid),
        .m_last(m_legacy_ps_tlast), .m_user(m_legacy_ps_tuser), .m_ready(m_legacy_ps_tready),
        .accepted_packets(legacy_accepted), .completed_packets(legacy_serialized), .idle(legacy_packet_idle),
        .faults(legacy_packet_faults), .fatal_level()
    );
    sealed_lwe lwe (
        .clk(udp_clk), .resetn(udp_resetn), .profile_ready(profile_ready), .profile_nonce(profile_nonce),
        .reply_data(legacy_reply), .reply_offer(legacy_offer),
        .reply_valid(legacy_offer && legacy_permit), .reply_ready(legacy_packet_ready),
        .accepted(legacy_accepted), .serialized(legacy_serialized), .enqueued(ps_enqueued),
        .completed(ps_completed), .completed_ticket(ps_completed_ticket), .reply_idle(legacy_packet_idle),
        .source_faults(dma_faults | legacy_packet_faults | mac_faults | profile_faults),
        .permit(legacy_permit), .irq(lwe_irq), .fatal(lwe_faults), .ticket(ps_ticket), .tapped(ps_tapped),
        .s_awaddr(s_lwe_awaddr),
        .s_awvalid(s_lwe_awvalid),
        .s_awready(s_lwe_awready),
        .s_wdata(s_lwe_wdata),
        .s_wstrb(s_lwe_wstrb),
        .s_wvalid(s_lwe_wvalid),
        .s_wready(s_lwe_wready),
        .s_bresp(s_lwe_bresp),
        .s_bvalid(s_lwe_bvalid),
        .s_bready(s_lwe_bready),
        .s_araddr(s_lwe_araddr),
        .s_arvalid(s_lwe_arvalid),
        .s_arready(s_lwe_arready),
        .s_rdata(s_lwe_rdata),
        .s_rresp(s_lwe_rresp),
        .s_rvalid(s_lwe_rvalid),
        .s_rready(s_lwe_rready)
    );
    assign event_irq = hwe_irq || lwe_irq;
    assign udp_causes = external_udp_causes |
        (rxr_egress_fault ? 32'h00000400 : 32'd0) |
        (profile_faults != 0 || foreign_dma ? 32'h01000000 : 32'd0) |
        (dma_faults != 0 ? 32'h00001000 : 32'd0) |
        (legacy_packet_faults != 0 ? 32'h00000008 : 32'd0) |
        (hwe_faults != 0 ? 32'h00000040 : 32'd0) |
        (lwe_faults != 0 ? 32'h00004000 : 32'd0) |
        (hrc_fault ? 32'h00000080 : 32'd0);
endmodule
`default_nettype wire
